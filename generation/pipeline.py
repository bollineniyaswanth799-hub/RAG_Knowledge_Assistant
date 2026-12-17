"""End-to-end retrieval-augmented question answering."""

from __future__ import annotations

import logging
from dataclasses import replace
from typing import TYPE_CHECKING

from langchain_core.documents import Document

from config.settings import settings
from generation.answer import (
    AnswerResult,
    GenerationError,
    generate_answer,
    response_style_for_question,
)
from retrieval.search import Retriever
from retrieval.tavily import WebSearchError, search_web

if TYPE_CHECKING:
    from langchain_chroma import Chroma


logger = logging.getLogger(__name__)


def answer_question(
    question: str,
    history: list[dict[str, str]],
    vector_store: "Chroma",
    k: int | None = None,
    metadata_filter: dict | None = None,
    web_search: bool = False,
) -> AnswerResult:
    """Retrieve fresh source chunks for every question, then generate an answer."""
    retrieval_k = k
    if retrieval_k is None:
        retrieval_k = (
            settings.retrieval_k
            if response_style_for_question(question) == "concise"
            else settings.retrieval_k_detailed
        )
    document_filter = (
        metadata_filter.get("document_id") if metadata_filter else None
    )
    allowed_document_ids = (
        document_filter.get("$in")
        if isinstance(document_filter, dict)
        else None
    )
    try:
        documents = (
            []
            if allowed_document_ids == []
            else Retriever(vector_store, k=retrieval_k).search(
                question,
                metadata_filter=metadata_filter,
            )
        )
    except Exception as exc:
        logger.exception("Similarity search against ChromaDB failed.")
        raise RuntimeError(
            "Could not retrieve indexed source chunks from ChromaDB. "
            "Check the application logs for details."
        ) from exc
    web_documents: list[Document] = []
    web_search_warning: str | None = None
    if web_search:
        try:
            web_documents = search_web(question)
        except WebSearchError as exc:
            logger.warning(
                "Tavily search failed; continuing with available context: %s",
                exc,
            )
            web_search_warning = str(exc)
        documents.extend(web_documents)

    try:
        answer = generate_answer(question, history, documents)
    except GenerationError as exc:
        if web_search_warning:
            raise GenerationError(
                f"{exc} Web search was also unavailable: {web_search_warning}"
            ) from exc
        raise
    if web_documents:
        web_sources = [
            {
                "title": str(document.metadata["title"]),
                "url": str(document.metadata["url"]),
                "excerpt": document.page_content,
            }
            for document in web_documents
        ]
        answer = replace(answer, web_sources=web_sources)
    if web_search_warning:
        return replace(
            answer,
            web_search_warning=web_search_warning,
        )
    if web_search and not web_documents:
        return replace(
            answer,
            web_search_warning=(
                "Tavily returned no usable web results. The answer uses available "
                "documents or Gemini general knowledge."
            ),
        )
    return answer
