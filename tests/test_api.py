from types import SimpleNamespace
import uuid

from fastapi.testclient import TestClient

import api.dependencies as api_dependencies

from api.dependencies import get_api_vector_store
from api.main import create_app
from generation.answer import AnswerResult
from utils import conversation_store, workspace_store


class EmptyStore:
    @staticmethod
    def get(**kwargs):
        return {"ids": [], "metadatas": []}


def _client() -> tuple[TestClient, object]:
    app = create_app()
    app.dependency_overrides[get_api_vector_store] = lambda: EmptyStore()
    return TestClient(app), app


def _use_temporary_workspace(tmp_path, monkeypatch):
    database_path = tmp_path / "conversations.sqlite3"
    monkeypatch.setattr(
        conversation_store,
        "settings",
        SimpleNamespace(sqlite_path=database_path),
    )
    monkeypatch.setattr(
        workspace_store,
        "settings",
        SimpleNamespace(sqlite_path=database_path),
    )
    return database_path


def test_health_and_status_report_real_backend_state(monkeypatch):
    import api.routers.health as health

    client, app = _client()
    app.state.gemini_status = "configured"

    assert client.get("/api/health").json() == {"status": "ok"}
    response = client.get("/api/status")

    assert response.status_code == 200
    assert response.json() == {
        "gemini_configured": bool(health.settings.gemini_api_key),
        "gemini_status": "configured",
        "tavily_configured": bool(getattr(health.settings, "tavily_api_key", "")),
        "vector_database_status": "ready",
    }


def test_api_vector_store_initialization_is_single_flight(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from time import sleep

    created = []

    def create_store(_embedding_model):
        sleep(0.03)
        store = object()
        created.append(store)
        return store

    api_dependencies._create_api_vector_store.cache_clear()
    monkeypatch.setattr(api_dependencies, "get_embedding_model", lambda: object())
    monkeypatch.setattr(api_dependencies, "get_vector_store", create_store)
    try:
        with ThreadPoolExecutor(max_workers=8) as executor:
            stores = list(executor.map(
                lambda _: api_dependencies.get_api_vector_store(),
                range(8),
            ))
    finally:
        api_dependencies._create_api_vector_store.cache_clear()

    assert len(created) == 1
    assert all(store is created[0] for store in stores)


def test_status_never_exposes_the_gemini_api_key(monkeypatch):
    import api.routers.health as health

    monkeypatch.setattr(
        health,
        "settings",
        SimpleNamespace(
            gemini_api_key="not-a-real-test-secret",
            tavily_api_key="another-test-secret",
        ),
    )
    client, app = _client()
    app.state.gemini_status = "configured"

    response = client.get("/api/status")

    assert response.status_code == 200
    assert response.json()["gemini_configured"] is True
    assert response.json()["tavily_configured"] is True
    assert "not-a-real-test-secret" not in response.text
    assert "another-test-secret" not in response.text


def test_cors_allows_only_explicit_local_frontend_origins(monkeypatch):
    monkeypatch.setenv(
        "FRONTEND_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    )
    client, _ = _client()

    allowed = client.options(
        "/api/chat",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    rejected = client.options(
        "/api/chat",
        headers={
            "Origin": "https://untrusted.example",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert rejected.status_code == 400
    assert "access-control-allow-origin" not in rejected.headers


def test_stats_returns_actual_store_statistics(monkeypatch):
    import api.routers.health as health

    expected = {
        "document_count": 2,
        "chunk_count": 7,
        "sources": [{"document_id": "doc-1", "source_name": "guide.pdf"}],
    }
    monkeypatch.setattr(health, "get_index_statistics", lambda store: expected)
    client, _ = _client()

    response = client.get("/api/stats")

    assert response.status_code == 200
    assert response.json() == expected


def test_upload_stages_safe_filename_and_index_reuses_ingestion(monkeypatch):
    import api.routers.sources as sources
    from api.services.uploads import UploadRegistry

    registry = UploadRegistry()
    monkeypatch.setattr(sources, "upload_registry", registry)
    indexed = []
    monkeypatch.setattr(
        sources,
        "ingest_file",
        lambda store, name, content: indexed.append((name, content)) or 2,
    )
    client, _ = _client()
    client_session = str(uuid.uuid4())

    uploaded = client.post(
        "/api/documents/upload",
        headers={"X-Client-Session": client_session},
        files=[("files", ("C:\\fakepath\\notes.txt", b"Useful content", "text/plain"))],
    )

    assert uploaded.status_code == 200
    upload = uploaded.json()["uploads"][0]
    assert upload["name"] == "notes.txt"
    assert upload["status"] == "Uploaded"

    indexed_response = client.post(
        "/api/sources/index",
        headers={"X-Client-Session": client_session},
        json={"upload_ids": [upload["upload_id"]]},
    )

    assert indexed_response.status_code == 200
    assert indexed_response.json()["results"][0]["status"] == "Indexed"
    assert indexed_response.json()["results"][0]["chunks_added"] == 2
    assert indexed == [("notes.txt", b"Useful content")]
    assert (
        registry.get_owned(uuid.UUID(client_session).hex, upload["upload_id"]).status
        == "Indexed"
    )


def test_upload_rejects_oversized_and_unsupported_files(monkeypatch):
    import api.services.uploads as uploads

    monkeypatch.setattr(
        uploads,
        "settings",
        SimpleNamespace(max_upload_mb=1),
    )
    client, _ = _client()
    headers = {"X-Client-Session": str(uuid.uuid4())}

    response = client.post(
        "/api/documents/upload",
        headers=headers,
        files=[
            ("files", ("large.txt", b"x" * (1024 * 1024 + 1), "text/plain")),
            ("files", ("archive.zip", b"content", "application/zip")),
        ],
    )

    assert response.status_code == 200
    results = response.json()["uploads"]
    assert results[0]["status"] == "Failed"
    assert "50 MB" not in results[0]["error"]
    assert "1 MB per-file limit" in results[0]["error"]
    assert results[1]["status"] == "Failed"
    assert "Unsupported file type" in results[1]["error"]


def test_sources_are_listed_from_chroma_and_session_uploads(monkeypatch):
    import api.routers.sources as sources

    stats = {
        "document_count": 1,
        "chunk_count": 4,
        "sources": [{"document_id": "doc-1", "source_name": "guide.pdf"}],
    }
    monkeypatch.setattr(sources, "get_index_statistics", lambda store: stats)
    client, _ = _client()

    response = client.get(
        "/api/sources",
        headers={"X-Client-Session": str(uuid.uuid4())},
    )

    assert response.status_code == 200
    assert response.json() == {
        "document_count": 1,
        "chunk_count": 4,
        "indexed": stats["sources"],
        "uploads": [],
    }


def test_url_indexing_keeps_multiple_urls_and_selected_limit(monkeypatch):
    import api.routers.sources as sources

    calls = []

    def fake_ingest(store, url, *, crawl_same_domain, max_pages):
        calls.append((url, crawl_same_domain, max_pages))
        return 3

    monkeypatch.setattr(sources, "ingest_website", fake_ingest)
    client, _ = _client()

    response = client.post(
        "/api/sources/url",
        json={
            "urls": ["https://example.test/one", "https://example.test/two"],
            "crawl_same_host": True,
            "max_pages": 8,
        },
    )

    assert response.status_code == 200
    assert [item["status"] for item in response.json()["results"]] == [
        "Indexed",
        "Indexed",
    ]
    assert calls == [
        ("https://example.test/one", True, 8),
        ("https://example.test/two", True, 8),
    ]


def test_url_indexing_validates_configured_page_cap(monkeypatch):
    import api.routers.sources as sources

    monkeypatch.setattr(
        sources,
        "settings",
        SimpleNamespace(max_crawl_pages=5),
    )
    client, _ = _client()

    response = client.post(
        "/api/sources/url",
        json={"urls": ["https://example.test/"], "crawl_same_host": True, "max_pages": 6},
    )

    assert response.status_code == 422
    assert "between 1 and 5" in response.json()["detail"]


def test_source_deletion_checks_the_existing_document_id(monkeypatch):
    import api.routers.sources as sources

    monkeypatch.setattr(
        sources,
        "get_index_statistics",
        lambda store: {
            "document_count": 1,
            "chunk_count": 2,
            "sources": [{"document_id": "known-id", "source_name": "guide.pdf"}],
        },
    )
    deleted = []
    monkeypatch.setattr(
        sources,
        "delete_document",
        lambda store, document_id: deleted.append(document_id) or 2,
    )
    monkeypatch.setattr(sources, "remove_source_from_all_projects", lambda source_id: 0)
    client, _ = _client()

    missing = client.delete("/api/sources/unknown-id")
    response = client.delete("/api/sources/known-id")

    assert missing.status_code == 404
    assert response.json() == {"document_id": "known-id", "chunks_deleted": 2}
    assert deleted == ["known-id"]


def test_chat_calls_existing_rag_pipeline_and_saves_citations(monkeypatch):
    import api.routers.chat as chat

    saved: dict[str, list[dict]] = {}
    seen = {}

    def fake_load(conversation_id):
        return list(saved.get(conversation_id, []))

    def fake_save(conversation_id, messages):
        saved[conversation_id] = list(messages)

    def fake_answer(
        question,
        history,
        vector_store,
        metadata_filter=None,
        web_search=False,
    ):
        seen.update(
            question=question,
            history=list(history),
            metadata_filter=metadata_filter,
            web_search=web_search,
        )
        return AnswerResult(
            answer="Grounded answer [S1].",
            citations=[{"id": "S1", "source_name": "guide.pdf", "page_number": 2}],
            sources=[{"id": "S1", "document_id": "doc-1"}],
        )

    monkeypatch.setattr(chat, "load_messages", fake_load)
    monkeypatch.setattr(chat, "save_messages", fake_save)
    monkeypatch.setattr(chat, "answer_question", fake_answer)
    monkeypatch.setattr(chat, "get_conversation_preferences", lambda values: {})
    client, app = _client()
    conversation_id = uuid.uuid4().hex

    response = client.post(
        "/api/chat",
        json={
            "question": " What is the concept? ",
            "conversation_id": conversation_id,
            "source_ids": ["doc-1"],
        },
    )

    assert response.status_code == 200
    assert response.json()["answer"] == "Grounded answer [S1]."
    assert response.json()["citations"][0]["page_number"] == 2
    assert seen == {
        "question": "What is the concept?",
        "history": [],
        "metadata_filter": {"document_id": {"$in": ["doc-1"]}},
        "web_search": False,
    }
    assert [message["role"] for message in saved[conversation_id]] == [
        "user",
        "assistant",
    ]
    assert app.state.gemini_status == "verified"


def test_chat_followup_uses_saved_history(monkeypatch):
    import api.routers.chat as chat

    conversation_id = uuid.uuid4().hex
    messages = [{"role": "user", "content": "First question"}]
    seen_history = []
    monkeypatch.setattr(chat, "load_messages", lambda value: list(messages))
    monkeypatch.setattr(
        chat,
        "save_messages",
        lambda value, current: messages.__setitem__(slice(None), current),
    )
    monkeypatch.setattr(chat, "get_conversation_preferences", lambda values: {})
    monkeypatch.setattr(
        chat,
        "answer_question",
        lambda question, history, store, metadata_filter=None, web_search=False: (
            seen_history.extend(history)
            or AnswerResult(answer="Follow-up answer.", citations=[], sources=[])
        ),
    )
    client, _ = _client()

    response = client.post(
        "/api/chat",
        json={"question": "Follow up", "conversation_id": conversation_id},
    )

    assert response.status_code == 200
    assert seen_history == [{"role": "user", "content": "First question"}]
    assert response.json()["conversation_id"] == conversation_id
    assert messages[-2:] == [
        {"role": "user", "content": "Follow up"},
        {
            "role": "assistant",
            "content": "Follow-up answer.",
            "citations": [],
            "sources": [],
            "citation_warning": None,
            "web_search_warning": None,
            "web_sources": [],
            "document_citations": [],
            "web_citations": [],
            "answer_origin": "general_knowledge",
        },
    ]


def test_chat_passes_web_search_option_and_returns_search_warning(monkeypatch):
    import api.routers.chat as chat

    seen = {}
    conversation_id = uuid.uuid4().hex
    monkeypatch.setattr(chat, "load_messages", lambda value: [])
    monkeypatch.setattr(chat, "save_messages", lambda value, messages: None)
    monkeypatch.setattr(chat, "get_conversation_preferences", lambda values: {})

    def fake_answer(
        question,
        history,
        vector_store,
        metadata_filter=None,
        web_search=False,
    ):
        seen["web_search"] = web_search
        return AnswerResult(
            answer="Answer with web context.",
            citations=[],
            sources=[],
            web_search_warning="No web results were found.",
        )

    monkeypatch.setattr(chat, "answer_question", fake_answer)
    client, _ = _client()

    response = client.post(
        "/api/chat",
        json={
            "question": "Question?",
            "conversation_id": conversation_id,
            "web_search": True,
        },
    )

    assert response.status_code == 200
    assert seen["web_search"] is True
    assert response.json()["web_search_warning"] == "No web results were found."


def test_chat_surfaces_missing_tavily_configuration(monkeypatch):
    import api.routers.chat as chat
    from retrieval.tavily import WebSearchError

    monkeypatch.setattr(chat, "load_messages", lambda value: [])
    monkeypatch.setattr(chat, "save_messages", lambda value, messages: None)
    monkeypatch.setattr(chat, "get_conversation_preferences", lambda values: {})
    monkeypatch.setattr(
        chat,
        "answer_question",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            WebSearchError("TAVILY_API_KEY is not configured.")
        ),
    )
    client, _ = _client()

    response = client.post(
        "/api/chat",
        json={"question": "Question?", "web_search": True},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "TAVILY_API_KEY is not configured."


def test_project_chat_retrieves_only_attached_project_sources(tmp_path, monkeypatch):
    import api.routers.chat as chat

    _use_temporary_workspace(tmp_path, monkeypatch)
    project_id = uuid.uuid4().hex
    seen = {}
    saved = {}
    monkeypatch.setattr(chat, "get_project", lambda value: {"id": value})
    monkeypatch.setattr(
        chat,
        "list_project_source_ids",
        lambda value: ["project-source"],
    )
    monkeypatch.setattr(chat, "load_messages", lambda value: list(saved.get(value, [])))
    monkeypatch.setattr(
        chat,
        "save_messages",
        lambda value, messages: saved.__setitem__(value, list(messages)),
    )
    monkeypatch.setattr(
        chat,
        "get_conversation_preferences",
        lambda values: {},
    )
    monkeypatch.setattr(chat, "set_conversation_preferences", lambda *args, **kwargs: None)

    def fake_answer(
        question,
        history,
        vector_store,
        metadata_filter=None,
        web_search=False,
    ):
        seen["metadata_filter"] = metadata_filter
        return AnswerResult(answer="Project answer.", citations=[], sources=[])

    monkeypatch.setattr(chat, "answer_question", fake_answer)
    client, _ = _client()

    response = client.post(
        "/api/chat",
        json={
            "question": "Project question",
            "project_id": project_id,
            "source_ids": ["project-source", "global-source"],
        },
    )

    assert response.status_code == 200
    assert seen["metadata_filter"] == {
        "document_id": {"$in": ["project-source"]}
    }


def test_project_chat_without_sources_can_use_general_knowledge(tmp_path, monkeypatch):
    import api.routers.chat as chat

    _use_temporary_workspace(tmp_path, monkeypatch)
    project_id = uuid.uuid4().hex
    monkeypatch.setattr(chat, "get_project", lambda value: {"id": value})
    monkeypatch.setattr(chat, "list_project_source_ids", lambda value: [])
    monkeypatch.setattr(chat, "load_messages", lambda value: [])
    monkeypatch.setattr(chat, "save_messages", lambda value, messages: None)
    monkeypatch.setattr(chat, "get_conversation_preferences", lambda values: {})
    monkeypatch.setattr(chat, "set_conversation_preferences", lambda *args, **kwargs: None)
    seen = {}

    def fake_answer(
        question,
        history,
        vector_store,
        metadata_filter=None,
        web_search=False,
    ):
        seen["metadata_filter"] = metadata_filter
        return AnswerResult(
            answer="A general answer.",
            citations=[],
            sources=[],
            answer_origin="general_knowledge",
        )

    monkeypatch.setattr(chat, "answer_question", fake_answer)
    client, _ = _client()

    response = client.post(
        "/api/chat",
        json={"question": "Project question", "project_id": project_id},
    )

    assert response.status_code == 200
    assert response.json()["answer"] == "A general answer."
    assert response.json()["answer_origin"] == "general_knowledge"
    assert seen["metadata_filter"] == {"document_id": {"$in": []}}


def test_regenerate_replaces_latest_assistant_message_without_repeating_turn(
    tmp_path,
    monkeypatch,
):
    import api.routers.chat as chat

    _use_temporary_workspace(tmp_path, monkeypatch)
    conversation_id = uuid.uuid4().hex
    saved = [
        {"role": "user", "content": "Question"},
        {"role": "assistant", "content": "Old answer"},
    ]
    seen_history = []
    monkeypatch.setattr(chat, "load_messages", lambda value: list(saved))
    monkeypatch.setattr(
        chat,
        "save_messages",
        lambda value, current: saved.__setitem__(slice(None), current),
    )
    monkeypatch.setattr(chat, "get_conversation_preferences", lambda values: {})
    monkeypatch.setattr(
        chat,
        "answer_question",
        lambda question, history, store, metadata_filter=None, web_search=False: (
            seen_history.extend(history)
            or AnswerResult(answer="New answer", citations=[], sources=[])
        ),
    )
    client, _ = _client()

    response = client.post(
        "/api/chat",
        json={
            "question": "Question",
            "conversation_id": conversation_id,
            "regenerate": True,
        },
    )

    assert response.status_code == 200
    assert seen_history == []
    assert [message["role"] for message in saved] == ["user", "assistant"]
    assert saved[-1]["content"] == "New answer"


def test_projects_crud_and_source_links_do_not_delete_rag_data(tmp_path, monkeypatch):
    import api.routers.projects as projects

    database_path = _use_temporary_workspace(tmp_path, monkeypatch)
    conversation_id = uuid.uuid4().hex
    conversation_store.save_messages(
        conversation_id,
        [{"role": "user", "content": "Keep this conversation"}],
    )
    monkeypatch.setattr(
        projects,
        "_indexed_sources",
        lambda store: [
            {
                "document_id": "doc-1",
                "source_name": "guide.pdf",
                "chunk_count": 3,
                "file_type": "pdf",
            }
        ],
    )
    client, _ = _client()

    created = client.post("/api/projects", json={"name": "Research"})
    project_id = created.json()["id"]
    attached = client.post(f"/api/projects/{project_id}/sources/doc-1")
    detail = client.get(f"/api/projects/{project_id}")
    renamed = client.patch(
        f"/api/projects/{project_id}",
        json={"name": "Research Notes"},
    )
    deleted = client.delete(f"/api/projects/{project_id}")

    assert created.status_code == 201
    assert attached.status_code == 200
    assert detail.json()["sources"][0]["document_id"] == "doc-1"
    assert renamed.json()["name"] == "Research Notes"
    assert deleted.status_code == 200
    assert conversation_store.load_messages(conversation_id)[0]["content"] == (
        "Keep this conversation"
    )
    assert database_path.exists()


def test_conversation_preferences_and_delete_all_keep_projects(tmp_path, monkeypatch):
    database_path = _use_temporary_workspace(tmp_path, monkeypatch)
    conversation_id = uuid.uuid4().hex
    project = workspace_store.create_project("Keep project")
    workspace_store.add_project_source(project["id"], "doc-1")
    conversation_store.save_messages(
        conversation_id,
        [{"role": "user", "content": "Original title"}],
    )
    workspace_store.set_conversation_preferences(
        conversation_id,
        title="Renamed title",
        archived=True,
        project_id=project["id"],
    )
    client, _ = _client()

    active = client.get("/api/conversations")
    archived = client.get("/api/conversations?include_archived=true")
    deleted = client.delete("/api/conversations")

    assert active.json()["conversations"] == []
    assert archived.json()["conversations"][0]["title"] == "Renamed title"
    assert archived.json()["conversations"][0]["archived"] is True
    assert deleted.json()["conversations_deleted"] == 1
    assert conversation_store.load_messages(conversation_id) == []
    assert workspace_store.get_project(project["id"]) is not None
    assert workspace_store.list_project_source_ids(project["id"]) == ["doc-1"]
    assert database_path.with_name("workspace.sqlite3").exists()


def test_image_studio_reports_provider_setup_without_faking_generation():
    client, _ = _client()

    response = client.get("/api/images/status")

    assert response.status_code == 200
    assert response.json()["configured"] is False
    assert response.json()["available_models"] == []
    assert "No supported image-generation provider" in response.json()["message"]


def test_conversation_endpoints_use_existing_sqlite_store(tmp_path, monkeypatch):
    _use_temporary_workspace(tmp_path, monkeypatch)
    conversation_id = uuid.uuid4().hex
    conversation_store.save_messages(
        conversation_id,
        [{"role": "user", "content": "Question"}],
    )
    client, _ = _client()

    listing = client.get("/api/conversations")
    conversation = client.get(f"/api/conversations/{conversation_id}")
    deletion = client.delete(f"/api/conversations/{conversation_id}")

    assert listing.status_code == 200
    assert listing.json()["conversations"][0]["id"] == conversation_id
    assert conversation.status_code == 200
    assert conversation.json()["messages"][0]["content"] == "Question"
    assert deletion.status_code == 200
    assert client.get(f"/api/conversations/{conversation_id}").status_code == 404
