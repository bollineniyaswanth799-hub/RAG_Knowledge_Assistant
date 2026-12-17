"""Persistent ChromaDB access and incremental document indexing."""

import hashlib
import json
from pathlib import Path
from typing import TYPE_CHECKING

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from config.settings import (
    DEFAULT_EMBEDDING_MODEL,
    settings,
)
from utils.identifiers import source_document_id

if TYPE_CHECKING:
    from langchain_chroma import Chroma

COLLECTION_NAME = "ai_knowledge_assistant"


def _collection_for_model(model_name: str) -> str:
    if model_name == DEFAULT_EMBEDDING_MODEL:
        return COLLECTION_NAME
    suffix = hashlib.sha256(model_name.encode("utf-8")).hexdigest()[:12]
    return f"{COLLECTION_NAME}_{suffix}"


def get_vector_store(
    embedding_function: Embeddings,
    *,
    collection_name: str | None = None,
    persist_directory: str | Path | None = None,
    embedding_model: str | None = None,
) -> "Chroma":
    """Open or create the persistent collection for the selected embedding model."""
    from langchain_chroma import Chroma

    model_name = (
        embedding_model
        or getattr(embedding_function, "model_name", None)
        or settings.embedding_model
    )
    directory = Path(persist_directory or settings.chroma_directory)
    directory.mkdir(parents=True, exist_ok=True)
    return Chroma(
        collection_name=collection_name or _collection_for_model(model_name),
        persist_directory=str(directory),
        embedding_function=embedding_function,
        collection_metadata={
            "embedding_model": model_name,
            "hnsw:space": "cosine",
        },
    )


def _read_ids(vector_store: "Chroma", where: dict[str, str]) -> set[str]:
    result = vector_store.get(where=where, include=["metadatas"])
    return set(result["ids"])


def _document_source(metadata: dict) -> tuple[str, str]:
    source = metadata.get("source") or metadata.get("url") or metadata.get("source_name")
    if not source:
        raise ValueError("Indexed documents must include source, url, or source_name metadata.")
    source_type = str(metadata.get("source_type") or metadata.get("file_type") or "document")
    return str(source), source_type


def index_documents(vector_store: "Chroma", documents: list[Document]) -> int:
    """Incrementally index chunks, replacing stale chunks for each source.

    Existing chunk IDs are left untouched, so identical re-ingestion does not
    regenerate embeddings. A changed source is added before its stale chunks are
    removed, preserving the previous index if embedding or insertion fails.
    """
    grouped: dict[str, list[Document]] = {}
    for document in documents:
        metadata = dict(document.metadata)
        source, source_type = _document_source(metadata)
        document_id = str(
            metadata.get("document_id")
            or source_document_id(source_type, source)
        )
        metadata.setdefault("source", source)
        metadata["document_id"] = document_id
        grouped.setdefault(document_id, []).append(
            Document(page_content=document.page_content, metadata=metadata)
        )

    inserted_count = 0
    for document_id, source_chunks in grouped.items():
        indexed_chunks = []
        chunk_ids = []
        for chunk_index, chunk in enumerate(source_chunks):
            metadata = {**chunk.metadata, "chunk_index": chunk_index}
            indexed_chunks.append(
                Document(page_content=chunk.page_content, metadata=metadata)
            )
            stable_data = json.dumps(
                {
                    "document_id": document_id,
                    "chunk_index": chunk_index,
                    "page_content": chunk.page_content,
                    "metadata": metadata,
                },
                sort_keys=True,
                ensure_ascii=False,
            )
            chunk_ids.append(hashlib.sha256(stable_data.encode("utf-8")).hexdigest())

        current_ids = _read_ids(vector_store, {"document_id": document_id})
        source_ids: set[str] = set()
        sources = {
            str(chunk.metadata["source"])
            for chunk in indexed_chunks
            if chunk.metadata.get("source")
        }
        source_names = {
            str(chunk.metadata["source_name"])
            for chunk in indexed_chunks
            if chunk.metadata.get("source_name")
        }
        for source in sources:
            source_ids.update(_read_ids(vector_store, {"source": source}))
        for source_name in source_names:
            source_ids.update(_read_ids(vector_store, {"source_name": source_name}))

        existing_ids = current_ids | source_ids
        desired_ids = set(chunk_ids)
        existing_chunk_ids = current_ids
        new_documents = [
            chunk
            for chunk_id, chunk in zip(chunk_ids, indexed_chunks)
            if chunk_id not in existing_chunk_ids
        ]
        new_ids = [
            chunk_id for chunk_id in chunk_ids if chunk_id not in existing_chunk_ids
        ]
        if new_documents:
            vector_store.add_documents(documents=new_documents, ids=new_ids)
            inserted_count += len(new_documents)

        stale_ids = existing_ids - desired_ids
        if stale_ids:
            vector_store.delete(ids=list(stale_ids))

    return inserted_count


def delete_document(vector_store: "Chroma", document_id: str) -> int:
    """Delete every indexed chunk for one document ID and return the count."""
    existing_ids = _read_ids(vector_store, {"document_id": document_id})
    if existing_ids:
        vector_store.delete(ids=list(existing_ids))
    return len(existing_ids)


def remove_source(vector_store: "Chroma", source: str) -> int:
    """Delete all chunks whose source metadata matches the given source."""
    existing_ids = _read_ids(vector_store, {"source": source})
    if existing_ids:
        vector_store.delete(ids=list(existing_ids))
    return len(existing_ids)


def get_index_statistics(
    vector_store: "Chroma",
    batch_size: int = 1000,
) -> dict:
    """Return chunk totals and per-document metadata using paged Chroma reads."""
    if batch_size <= 0:
        raise ValueError("Statistics batch size must be a positive integer.")

    documents: dict[str, dict] = {}
    chunk_count = 0
    offset = 0
    while True:
        batch = vector_store.get(
            limit=batch_size,
            offset=offset,
            include=["metadatas"],
        )
        ids = batch.get("ids", [])
        if not ids:
            break
        metadatas = batch.get("metadatas") or []
        chunk_count += len(ids)
        for metadata in metadatas:
            metadata = metadata or {}
            source = str(
                metadata.get("source")
                or metadata.get("url")
                or metadata.get("source_name")
                or "Unknown source"
            )
            source_type = str(
                metadata.get("source_type")
                or metadata.get("file_type")
                or "document"
            )
            document_id = str(
                metadata.get("document_id")
                or source_document_id(source_type, source)
            )
            record = documents.setdefault(
                document_id,
                {
                    "document_id": document_id,
                    "source": source,
                    "source_name": str(
                        metadata.get("source_name")
                        or metadata.get("title")
                        or source
                    ),
                    "chunk_count": 0,
                    "page_numbers": set(),
                    "url": metadata.get("url")
                    or (source if source.startswith(("http://", "https://")) else None),
                    "file_type": metadata.get("file_type"),
                    "source_type": source_type,
                },
            )
            record["chunk_count"] += 1
            page_number = metadata.get("page_number")
            if isinstance(page_number, int) and not isinstance(page_number, bool):
                record["page_numbers"].add(page_number)
        offset += len(ids)
        if len(ids) < batch_size:
            break

    sources = []
    for record in documents.values():
        record["page_numbers"] = sorted(record["page_numbers"])
        sources.append(record)
    sources.sort(key=lambda item: (item["source_name"].casefold(), item["document_id"]))
    return {
        "document_count": len(sources),
        "chunk_count": chunk_count,
        "sources": sources,
    }


def replace_documents(vector_store: "Chroma", documents: list[Document]) -> int:
    """Compatibility wrapper; indexing is now incremental and idempotent."""
    return index_documents(vector_store, documents)
