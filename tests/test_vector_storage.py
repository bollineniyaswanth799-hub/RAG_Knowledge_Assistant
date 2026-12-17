from __future__ import annotations

from langchain_core.documents import Document
import pytest

from retrieval.search import Retriever
from vectorstore.chroma_store import (
    _collection_for_model,
    delete_document,
    get_index_statistics,
    index_documents,
)


class MemoryVectorStore:
    def __init__(self):
        self.records: dict[str, Document] = {}
        self.last_search: tuple[str, int, dict | None] | None = None

    def get(self, where=None, include=None, limit=None, offset=0):
        where = where or {}
        matches = [
            (record_id, document)
            for record_id, document in self.records.items()
            if all(document.metadata.get(key) == value for key, value in where.items())
        ]
        if limit is not None:
            matches = matches[offset : offset + limit]
        return {
            "ids": [record_id for record_id, _ in matches],
            "metadatas": [document.metadata for _, document in matches],
        }

    def add_documents(self, documents, ids):
        self.records.update(zip(ids, documents))

    def delete(self, ids):
        for record_id in ids:
            self.records.pop(record_id, None)

    def similarity_search(self, query, k, filter=None):
        self.last_search = (query, k, filter)
        matches = list(self.records.values())
        if filter:
            matches = [
                document
                for document in matches
                if all(document.metadata.get(key) == value for key, value in filter.items())
            ]
        return matches[:k]


def _chunks(document_id: str, source: str, texts: list[str]) -> list[Document]:
    return [
        Document(
            page_content=text,
            metadata={
                "document_id": document_id,
                "source": source,
                "source_name": source,
                "source_type": "file",
                "file_type": "pdf",
                "page_number": page_number,
            },
        )
        for page_number, text in enumerate(texts, start=1)
    ]


def test_indexing_is_incremental_idempotent_and_preserves_metadata():
    store = MemoryVectorStore()
    first = _chunks("doc-one", "guide.pdf", ["first page", "second page"])
    second = _chunks("doc-two", "notes.pdf", ["separate source"])

    assert index_documents(store, first) == 2
    assert index_documents(store, first) == 0
    assert index_documents(store, second) == 1
    assert len(store.records) == 3
    assert {doc.metadata["file_type"] for doc in store.records.values()} == {"pdf"}
    assert {doc.metadata["page_number"] for doc in store.records.values()} == {1, 2}


def test_changed_source_replaces_old_chunks():
    store = MemoryVectorStore()
    assert index_documents(store, _chunks("old-id", "guide.pdf", ["old content"])) == 1
    assert index_documents(store, _chunks("new-id", "guide.pdf", ["new content"])) == 1

    assert len(store.records) == 1
    indexed = next(iter(store.records.values()))
    assert indexed.page_content == "new content"
    assert indexed.metadata["document_id"] == "new-id"


def test_website_chunks_get_stable_ids_and_keep_url_metadata():
    store = MemoryVectorStore()
    page = Document(
        page_content="Useful website content",
        metadata={
            "source": "https://example.com/guide",
            "source_type": "url",
            "url": "https://example.com/guide",
            "title": "Guide",
        },
    )

    assert index_documents(store, [page]) == 1
    document_id = next(iter(store.records.values())).metadata["document_id"]
    assert index_documents(store, [page]) == 0

    indexed = next(iter(store.records.values()))
    assert indexed.metadata["document_id"] == document_id
    assert indexed.metadata["url"] == "https://example.com/guide"
    assert indexed.metadata["title"] == "Guide"


def test_delete_document_removes_every_chunk_for_its_id():
    store = MemoryVectorStore()
    index_documents(store, _chunks("doc-one", "guide.pdf", ["one", "two"]))
    index_documents(store, _chunks("doc-two", "notes.pdf", ["three"]))

    assert delete_document(store, "doc-one") == 2
    assert len(store.records) == 1
    assert next(iter(store.records.values())).metadata["document_id"] == "doc-two"
    assert delete_document(store, "missing") == 0


def test_statistics_count_sources_chunks_and_pages():
    store = MemoryVectorStore()
    index_documents(store, _chunks("doc-one", "guide.pdf", ["one", "two"]))
    index_documents(store, _chunks("doc-two", "https://example.com", ["three"]))
    stats = get_index_statistics(store, batch_size=2)

    assert stats["document_count"] == 2
    assert stats["chunk_count"] == 3
    guide = next(item for item in stats["sources"] if item["document_id"] == "doc-one")
    assert guide["chunk_count"] == 2
    assert guide["page_numbers"] == [1, 2]


def test_retriever_uses_configurable_top_k_filter_and_empty_query():
    store = MemoryVectorStore()
    index_documents(store, _chunks("doc-one", "guide.pdf", ["one", "two"]))
    retriever = Retriever(store, k=1)

    assert len(retriever.search("question")) == 1
    assert store.last_search == ("question", 1, None)
    filtered = retriever.search("question", k=2, metadata_filter={"page_number": 2})
    assert [document.metadata["page_number"] for document in filtered] == [2]
    assert retriever.search("  ") == []


def test_retriever_rejects_non_positive_top_k():
    store = MemoryVectorStore()

    with pytest.raises(ValueError, match="positive integer"):
        Retriever(store, k=0)


def test_embedding_model_names_use_separate_persistent_collections():
    default_name = "sentence-transformers/all-MiniLM-L6-v2"
    custom_name = "sentence-transformers/all-mpnet-base-v2"

    assert _collection_for_model(default_name) != _collection_for_model(custom_name)
    assert _collection_for_model(custom_name) == _collection_for_model(custom_name)


def test_embedding_provider_caches_configured_model(monkeypatch):
    import embeddings.provider as provider

    constructed = []

    class FakeEmbeddings:
        def __init__(self, **kwargs):
            self.kwargs = kwargs
            constructed.append(self)

    monkeypatch.setattr(provider, "HuggingFaceEmbeddings", FakeEmbeddings)
    provider._create_embedding_model.cache_clear()
    try:
        first = provider.get_embedding_model("test/embedding-model")
        second = provider.get_embedding_model("test/embedding-model")
    finally:
        provider._create_embedding_model.cache_clear()

    assert first is second
    assert len(constructed) == 1
    assert constructed[0].kwargs["model_name"] == "test/embedding-model"
    assert constructed[0].kwargs["encode_kwargs"]["normalize_embeddings"] is True


def test_chroma_persistence_and_recovery(tmp_path):
    from langchain_core.embeddings import Embeddings
    from vectorstore.chroma_store import delete_document, get_vector_store

    class TinyEmbeddings(Embeddings):
        @staticmethod
        def _vector(text: str) -> list[float]:
            terms = set(text.lower().split())
            return [
                float("alpha" in terms),
                float("beta" in terms),
                float(len(text) + 1),
            ]

        def embed_documents(self, texts: list[str]) -> list[list[float]]:
            return [self._vector(text) for text in texts]

        def embed_query(self, text: str) -> list[float]:
            return self._vector(text)

    model = TinyEmbeddings()
    store = get_vector_store(
        model,
        collection_name="test_persistence",
        persist_directory=tmp_path,
        embedding_model="test/tiny",
    )
    chunks = _chunks("persistent-doc", "guide.pdf", ["alpha fact"])
    assert index_documents(store, chunks) == 1
    del store

    recovered_store = get_vector_store(
        model,
        collection_name="test_persistence",
        persist_directory=tmp_path,
        embedding_model="test/tiny",
    )
    result = Retriever(recovered_store, k=1).search("alpha")
    assert result[0].page_content == "alpha fact"
    assert result[0].metadata["page_number"] == 1
    stats = get_index_statistics(recovered_store)
    assert stats["document_count"] == 1
    assert stats["chunk_count"] == 1
    assert delete_document(recovered_store, "persistent-doc") == 1
