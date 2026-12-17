"""Stable identifiers for indexed sources and their content."""

import hashlib
import uuid

DEFAULT_EMBEDDING_NAMESPACE = "ai-knowledge-assistant"


def content_document_id(file_type: str, content: bytes) -> str:
    digest = hashlib.sha256(content).hexdigest()
    return str(
        uuid.uuid5(
            uuid.NAMESPACE_URL,
            f"{DEFAULT_EMBEDDING_NAMESPACE}:file:{file_type}:{digest}",
        )
    )


def source_document_id(source_type: str, source: str) -> str:
    return str(
        uuid.uuid5(
            uuid.NAMESPACE_URL,
            f"{DEFAULT_EMBEDDING_NAMESPACE}:{source_type}:{source}",
        )
    )
