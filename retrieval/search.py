"""Reusable similarity retrieval interface."""

from __future__ import annotations

from typing import TYPE_CHECKING

from langchain_core.documents import Document

from config.settings import settings

if TYPE_CHECKING:
    from langchain_chroma import Chroma


class Retriever:
    """Search a vector store with configurable top-k and metadata filtering."""

    def __init__(self, vector_store: "Chroma", k: int | None = None):
        self.vector_store = vector_store
        self.k = settings.retrieval_k if k is None else k
        if self.k <= 0:
            raise ValueError("Retrieval top-k must be a positive integer.")

    def search(
        self,
        query: str,
        *,
        k: int | None = None,
        metadata_filter: dict | None = None,
    ) -> list[Document]:
        if not query.strip():
            return []
        result_limit = self.k if k is None else k
        if result_limit <= 0:
            raise ValueError("Retrieval top-k must be a positive integer.")
        return self.vector_store.similarity_search(
            query,
            k=result_limit,
            filter=metadata_filter,
        )


def retrieve_documents(
    query: str,
    vector_store: "Chroma",
    k: int | None = None,
    metadata_filter: dict | None = None,
) -> list[Document]:
    """Compatibility function for callers using the original retrieval API."""
    return Retriever(vector_store, k=k).search(query, metadata_filter=metadata_filter)
