"""Build source references and safely serialized passages for answer generation."""

import json
from typing import TypedDict

from langchain_core.documents import Document


class SourceMetadata(TypedDict, total=False):
    id: str
    source: str
    source_name: str
    title: str
    url: str
    file_type: str
    page_number: int
    row_number: int
    document_id: str
    source_type: str


class Citation(SourceMetadata, total=False):
    label: str
    supporting_passages: list[str]


def _source_metadata(metadata: dict, source_id: str) -> SourceMetadata:
    source = str(metadata.get("source") or metadata.get("url") or "Unknown source")
    source_name = str(
        metadata.get("source_name") or metadata.get("title") or source
    )
    result: SourceMetadata = {
        "id": source_id,
        "source": source,
        "source_name": source_name,
    }
    for key in ("title", "url", "file_type", "document_id", "source_type"):
        value = metadata.get(key)
        if isinstance(value, str) and value:
            result[key] = value
    for key in ("page_number", "row_number"):
        value = metadata.get(key)
        if isinstance(value, int) and not isinstance(value, bool):
            result[key] = value
    if "url" not in result and source.startswith(("http://", "https://")):
        result["url"] = source
    return result


def _source_key(metadata: SourceMetadata) -> tuple:
    return (
        metadata.get("document_id"),
        metadata.get("source"),
        metadata.get("source_name"),
        metadata.get("url"),
        metadata.get("page_number"),
        metadata.get("row_number"),
        metadata.get("title"),
    )


def _label(metadata: SourceMetadata) -> str:
    label = metadata["source_name"]
    if "page_number" in metadata:
        label += f", page {metadata['page_number']}"
    if "row_number" in metadata:
        label += f", row {metadata['row_number']}"
    return label


def _serialize_passage(source_id: str, passage: str, source_type: str) -> str:
    return json.dumps(
        {"source_id": source_id, "source_type": source_type, "passage": passage},
        ensure_ascii=False,
        separators=(",", ":"),
    )


def build_citation_context(
    documents: list[Document],
    max_chars: int | None = None,
) -> tuple[str, list[Citation]]:
    """Create JSON-encoded context and verified source citations.

    The context is data, not prompt syntax. When a character budget is supplied,
    passages are truncated to fit and citations include only text actually sent.
    """
    context_parts: list[str] = []
    citations: list[Citation] = []
    source_ids: dict[tuple, str] = {}
    context_length = 0

    for document in documents:
        metadata = _source_metadata(document.metadata, "")
        source_type = metadata.get("source_type", "document")
        key = _source_key(metadata)
        source_id = source_ids.get(key)
        if source_id is None:
            source_id = f"S{len(citations) + 1}"
        separator_length = 1 if context_parts else 0
        available = (
            max_chars - context_length - separator_length
            if max_chars is not None
            else None
        )
        passage = document.page_content
        encoded = _serialize_passage(source_id, passage, source_type)

        if available is not None and len(encoded) > available:
            empty_length = len(_serialize_passage(source_id, "", source_type))
            max_passage_length = max(0, available - empty_length)
            low, high = 0, min(len(passage), max_passage_length)
            while low < high:
                middle = (low + high + 1) // 2
                if len(_serialize_passage(source_id, passage[:middle], source_type)) <= available:
                    low = middle
                else:
                    high = middle - 1
            passage = passage[:low]
            encoded = _serialize_passage(source_id, passage, source_type)
            if not passage:
                break

        if source_id not in source_ids.values():
            citation_metadata = _source_metadata(document.metadata, source_id)
            citation: Citation = {
                **citation_metadata,
                "label": _label(citation_metadata),
                "supporting_passages": [],
            }
            citations.append(citation)
            source_ids[key] = source_id
        citation_index = next(
            index for index, item in enumerate(citations) if item["id"] == source_id
        )
        citations[citation_index]["supporting_passages"].append(passage)
        context_parts.append(encoded)
        context_length += len(encoded) + separator_length

        if max_chars is not None and len(encoded) < len(
            _serialize_passage(source_id, document.page_content, source_type)
        ):
            break

    return "\n".join(context_parts), citations
