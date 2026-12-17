from types import SimpleNamespace

import pytest
from langchain_core.documents import Document

import generation.pipeline as pipeline_module
from generation.answer import AnswerResult
from retrieval.tavily import WebSearchError
from generation.pipeline import answer_question


class CountingStore:
    def __init__(self):
        self.searches = []

    def similarity_search(self, query, k, filter=None):
        self.searches.append((query, k, filter))
        return [
            Document(
                page_content=f"retrieved result {len(self.searches)}",
                metadata={"source": "notes.txt"},
            )
        ]


def test_pipeline_retrieves_again_for_every_question(monkeypatch):
    store = CountingStore()
    received_documents = []
    received_questions = []

    def fake_generate(question, history, documents):
        received_questions.append(question)
        received_documents.append(documents[0].page_content)
        return AnswerResult(answer="answer", citations=[], sources=[])

    monkeypatch.setattr(pipeline_module, "generate_answer", fake_generate)

    answer_question("First?", [], store, k=3)
    answer_question("Follow-up?", [{"role": "user", "content": "First?"}], store, k=3)

    assert store.searches == [("First?", 3, None), ("Follow-up?", 3, None)]
    assert received_questions == ["First?", "Follow-up?"]
    assert received_documents == ["retrieved result 1", "retrieved result 2"]


def test_pipeline_passes_source_selection_filter(monkeypatch):
    store = CountingStore()
    monkeypatch.setattr(
        pipeline_module,
        "generate_answer",
        lambda question, history, documents: AnswerResult(
            answer="answer",
            citations=[],
            sources=[],
        ),
    )
    metadata_filter = {"document_id": {"$in": ["doc-1"]}}

    answer_question("Question?", [], store, metadata_filter=metadata_filter)

    assert store.searches == [("Question?", 5, metadata_filter)]


def test_pipeline_uses_broader_retrieval_for_explanatory_questions(monkeypatch):
    store = CountingStore()
    monkeypatch.setattr(
        pipeline_module,
        "settings",
        SimpleNamespace(retrieval_k=5, retrieval_k_detailed=8),
    )
    monkeypatch.setattr(
        pipeline_module,
        "generate_answer",
        lambda question, history, documents: AnswerResult(
            answer="answer",
            citations=[],
            sources=[],
        ),
    )

    answer_question("What is the filing date?", [], store)
    answer_question("Explain key concepts across these sources.", [], store)

    assert store.searches == [
        ("What is the filing date?", 5, None),
        ("Explain key concepts across these sources.", 8, None),
    ]


def test_pipeline_reports_chroma_retrieval_failure():
    class BrokenStore:
        def similarity_search(self, query, k, filter=None):
            raise OSError("database unavailable")

    with pytest.raises(RuntimeError, match="retrieve indexed source chunks"):
        answer_question("Question?", [], BrokenStore())


def test_pipeline_skips_chroma_query_for_empty_project_source_filter(monkeypatch):
    class StoreThatMustNotBeQueried:
        def similarity_search(self, query, k, filter=None):
            raise AssertionError("an empty project filter must not query Chroma")

    monkeypatch.setattr(
        pipeline_module,
        "generate_answer",
        lambda question, history, documents: AnswerResult(
            answer="General answer.",
            citations=[],
            sources=[],
            answer_origin="general_knowledge",
        ),
    )

    result = answer_question(
        "Question?",
        [],
        StoreThatMustNotBeQueried(),
        metadata_filter={"document_id": {"$in": []}},
    )

    assert result.answer == "General answer."


def test_pipeline_combines_tavily_results_with_chroma_for_answer(monkeypatch):
    store = CountingStore()
    web_result = Document(
        page_content="A useful current web excerpt.",
        metadata={
            "source_name": "Web guide",
            "title": "Web guide",
            "url": "https://example.com/guide",
            "file_type": "web",
        },
    )
    received = {}
    monkeypatch.setattr(pipeline_module, "search_web", lambda query: [web_result])

    def fake_generate(question, history, documents):
        received["documents"] = documents
        return AnswerResult(answer="Combined answer.", citations=[], sources=[])

    monkeypatch.setattr(pipeline_module, "generate_answer", fake_generate)

    result = answer_question(
        "What are the latest AI developments?",
        [],
        store,
        web_search=True,
    )

    assert [document.page_content for document in received["documents"]] == [
        "retrieved result 1",
        "A useful current web excerpt.",
    ]
    assert received["documents"][1].metadata["url"] == "https://example.com/guide"
    assert result.web_search_warning is None
    assert result.web_sources == [
        {
            "title": "Web guide",
            "url": "https://example.com/guide",
            "excerpt": "A useful current web excerpt.",
        }
    ]


def test_pipeline_warns_when_enabled_web_search_has_no_results(monkeypatch):
    store = CountingStore()
    monkeypatch.setattr(pipeline_module, "search_web", lambda query: [])
    monkeypatch.setattr(
        pipeline_module,
        "generate_answer",
        lambda question, history, documents: AnswerResult(
            answer="Local answer.",
            citations=[],
            sources=[],
        ),
    )

    result = answer_question("Question?", [], store, web_search=True)

    assert result.answer == "Local answer."
    assert "no usable web results" in result.web_search_warning


def test_pipeline_falls_back_to_gemini_when_tavily_is_unavailable(monkeypatch):
    class EmptyStore:
        def similarity_search(self, query, k, filter=None):
            return []

    received = {}

    def failed_search(query):
        raise WebSearchError("Tavily search timed out.")

    def fake_generate(question, history, documents):
        received["documents"] = documents
        return AnswerResult(
            answer="A general answer from Gemini.",
            citations=[],
            sources=[],
            answer_origin="general_knowledge",
        )

    monkeypatch.setattr(pipeline_module, "search_web", failed_search)
    monkeypatch.setattr(pipeline_module, "generate_answer", fake_generate)

    result = answer_question(
        "General question?",
        [],
        EmptyStore(),
        web_search=True,
    )

    assert received["documents"] == []
    assert result.answer == "A general answer from Gemini."
    assert result.web_search_warning == "Tavily search timed out."


def test_pipeline_reports_both_provider_failures_when_gemini_is_unavailable(
    monkeypatch,
):
    store = CountingStore()

    monkeypatch.setattr(
        pipeline_module,
        "search_web",
        lambda query: (_ for _ in ()).throw(
            WebSearchError("Tavily is unavailable.")
        ),
    )
    monkeypatch.setattr(
        pipeline_module,
        "generate_answer",
        lambda *args: (_ for _ in ()).throw(
            pipeline_module.GenerationError("Gemini request failed.")
        ),
    )

    with pytest.raises(
        pipeline_module.GenerationError,
        match="Gemini request failed.*Tavily is unavailable",
    ):
        answer_question("Question?", [], store, web_search=True)
