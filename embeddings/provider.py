"""HuggingFace sentence-transformer embeddings."""

from functools import lru_cache
from threading import Lock

from langchain_huggingface import HuggingFaceEmbeddings

from config.settings import settings

_embedding_model_lock = Lock()


@lru_cache(maxsize=4)
def _create_embedding_model(model_name: str) -> HuggingFaceEmbeddings:
    return HuggingFaceEmbeddings(
        model_name=model_name,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


def get_embedding_model(model_name: str | None = None) -> HuggingFaceEmbeddings:
    """Get one cached HuggingFace embedding model per name."""
    with _embedding_model_lock:
        return _create_embedding_model(model_name or settings.embedding_model)
