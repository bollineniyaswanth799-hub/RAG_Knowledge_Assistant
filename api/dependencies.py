"""Shared backend resources for FastAPI requests."""

from functools import lru_cache
from threading import Lock

from embeddings.provider import get_embedding_model
from vectorstore.chroma_store import get_vector_store

_vector_store_lock = Lock()


@lru_cache(maxsize=1)
def _create_api_vector_store():
    """Open the existing persistent Chroma collection once per API process."""
    return get_vector_store(get_embedding_model())


def get_api_vector_store():
    with _vector_store_lock:
        return _create_api_vector_store()
