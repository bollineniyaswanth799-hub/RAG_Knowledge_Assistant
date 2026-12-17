"""Document ingestion orchestration: extraction, chunking, and indexing."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from ingestion.chunking import split_documents
from ingestion.document_loader import load_file
from ingestion.loaders import load_website_documents
from vectorstore.chroma_store import index_documents

if TYPE_CHECKING:
    from langchain_chroma import Chroma


logger = logging.getLogger(__name__)


def ingest_file(vector_store: Chroma, file_name: str, content: bytes) -> int:
    """Extract and index a file, returning the number of newly embedded chunks."""
    documents = load_file(file_name, content)
    chunks = split_documents(documents)
    try:
        return index_documents(vector_store, chunks)
    except Exception:
        logger.exception("Embedding or ChromaDB storage failed for an uploaded file.")
        raise


def ingest_website(
    vector_store: Chroma,
    url: str,
    *,
    crawl_same_domain: bool = False,
    max_pages: int | None = None,
) -> int:
    """Fetch, chunk, and index a public page, optionally crawling same-host links."""
    documents = load_website_documents(
        url,
        crawl_same_domain=crawl_same_domain,
        max_pages=max_pages,
    )
    chunks = split_documents(documents)
    try:
        return index_documents(vector_store, chunks)
    except Exception:
        logger.exception("Embedding or ChromaDB storage failed for website content.")
        raise
