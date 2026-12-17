"""Extraction and metadata assignment for uploaded knowledge documents."""

import csv
import io
from pathlib import Path
from zipfile import BadZipFile

import pymupdf
from docx import Document as WordDocument
from docx.opc.exceptions import PackageNotFoundError
from langchain_core.documents import Document
from lxml.etree import XMLSyntaxError

from config.settings import settings
from utils.identifiers import content_document_id

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md", ".csv"}


def create_document_id(file_type: str, content: bytes) -> str:
    """Return a stable unique ID for a file's type and byte content."""
    return content_document_id(file_type, content)


def _validate_file_size(source_name: str, size_bytes: int) -> None:
    if size_bytes > settings.max_upload_mb * 1024 * 1024:
        raise ValueError(
            f"{source_name} exceeds the {settings.max_upload_mb} MB per-file limit."
        )


def load_file(file_name: str, content: bytes) -> list[Document]:
    """Extract a supported upload into documents carrying source metadata."""
    source_name = Path(file_name).name
    file_type = Path(file_name).suffix.lower().lstrip(".")
    if f".{file_type}" not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type: {Path(file_name).suffix or '(no extension)'}")
    if not content:
        raise ValueError(f"{source_name} is empty.")
    _validate_file_size(source_name, len(content))

    document_id = create_document_id(file_type, content)
    if file_type == "pdf":
        documents = _load_pdf(source_name, file_type, document_id, content)
    elif file_type == "docx":
        documents = _load_docx(source_name, file_type, document_id, content)
    elif file_type == "csv":
        documents = _load_csv(source_name, file_type, document_id, content)
    else:
        try:
            text = content.decode("utf-8-sig").strip()
        except UnicodeDecodeError as exc:
            raise ValueError(f"{source_name} must be UTF-8 encoded.") from exc
        documents = [_make_document(text, source_name, file_type, document_id)] if text else []

    if not documents:
        if file_type == "pdf":
            raise ValueError(
                f"No selectable text could be extracted from {source_name}. "
                "It may be a scanned or image-only PDF; OCR is required before it "
                "can be indexed."
            )
        raise ValueError(f"No text could be extracted from {source_name}.")
    return documents


def _base_metadata(source_name: str, file_type: str, document_id: str) -> dict[str, str]:
    return {
        "source": source_name,
        "source_name": source_name,
        "file_type": file_type,
        "source_type": "file",
        "document_id": document_id,
    }


def _make_document(
    text: str,
    source_name: str,
    file_type: str,
    document_id: str,
    **extra_metadata: int,
) -> Document:
    return Document(
        page_content=text,
        metadata={
            **_base_metadata(source_name, file_type, document_id),
            **extra_metadata,
        },
    )


def _load_pdf(
    source_name: str, file_type: str, document_id: str, content: bytes
) -> list[Document]:
    try:
        pdf = pymupdf.open(stream=content, filetype="pdf")
    except (pymupdf.FileDataError, pymupdf.EmptyFileError, ValueError) as exc:
        raise ValueError(f"{source_name} is not a readable PDF.") from exc

    with pdf:
        if pdf.needs_pass:
            raise ValueError(
                f"{source_name} is password-protected; encrypted PDFs are not supported."
            )
        if pdf.page_count > 5000:
            raise ValueError(f"{source_name} exceeds the 5,000-page PDF limit.")
        documents = []
        for page_number, page in enumerate(pdf, start=1):
            text = page.get_text().strip()
            if text:
                documents.append(
                    _make_document(
                        text,
                        source_name,
                        file_type,
                        document_id,
                        page_number=page_number,
                    )
                )
        return documents


def _load_docx(
    source_name: str, file_type: str, document_id: str, content: bytes
) -> list[Document]:
    try:
        docx = WordDocument(io.BytesIO(content))
    except (PackageNotFoundError, BadZipFile, XMLSyntaxError, KeyError, ValueError) as exc:
        raise ValueError(f"{source_name} is not a readable DOCX file.") from exc

    sections = [
        paragraph.text.strip()
        for paragraph in docx.paragraphs
        if paragraph.text.strip()
    ]
    for table in docx.tables:
        for row in table.rows:
            values = [cell.text.strip() for cell in row.cells]
            if any(values):
                sections.append(" | ".join(values))
    text = "\n".join(sections)
    return [_make_document(text, source_name, file_type, document_id)] if text else []


def _load_csv(
    source_name: str, file_type: str, document_id: str, content: bytes
) -> list[Document]:
    try:
        text = content.decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
        if not reader.fieldnames or not any(name and name.strip() for name in reader.fieldnames):
            raise ValueError(f"{source_name} has no CSV header row.")
        documents = []
        for row_number, row in enumerate(reader, start=2):
            fields = [
                f"{key}: {value}"
                for key, value in row.items()
                if key is not None and value is not None and value.strip()
            ]
            if fields:
                documents.append(
                    _make_document(
                        "\n".join(fields),
                        source_name,
                        file_type,
                        document_id,
                        row_number=row_number,
                    )
                )
        return documents
    except (UnicodeDecodeError, csv.Error) as exc:
        raise ValueError(f"{source_name} is not a readable UTF-8 CSV file.") from exc
