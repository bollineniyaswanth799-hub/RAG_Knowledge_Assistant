from io import BytesIO
from types import SimpleNamespace

import pymupdf
import pytest
from docx import Document as WordDocument
from langchain_core.documents import Document

from config.settings import load_settings
from ingestion.chunking import split_documents
from ingestion.document_loader import _validate_file_size, load_file
from ingestion.pipeline import ingest_file


def _pdf_bytes(*page_texts: str) -> bytes:
    pdf = pymupdf.open()
    for text in page_texts:
        page = pdf.new_page()
        page.insert_text((72, 72), text)
    content = pdf.tobytes()
    pdf.close()
    return content


def _docx_bytes(text: str) -> bytes:
    document = WordDocument()
    document.add_paragraph(text)
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def test_supported_formats_extract_content_and_metadata():
    cases = [
        ("notes.txt", b"Plain text body", "Plain text body", "txt"),
        ("notes.md", b"# Markdown body", "# Markdown body", "md"),
        ("rows.csv", b"name,city\nAda,London\n", "name: Ada", "csv"),
        ("report.docx", _docx_bytes("Word document body"), "Word document body", "docx"),
    ]

    for name, content, expected_text, expected_type in cases:
        documents = load_file(name, content)

        assert expected_text in documents[0].page_content
        assert documents[0].metadata["source_name"] == name
        assert documents[0].metadata["file_type"] == expected_type
        assert documents[0].metadata["document_id"]


def test_pdf_pages_retain_page_numbers_and_share_document_id():
    documents = load_file("report.pdf", _pdf_bytes("First page", "Second page"))

    assert [document.metadata["page_number"] for document in documents] == [1, 2]
    assert documents[0].metadata["document_id"] == documents[1].metadata["document_id"]
    assert [document.metadata["source_name"] for document in documents] == [
        "report.pdf",
        "report.pdf",
    ]
    assert "First page" in documents[0].page_content


def test_pdf_without_selectable_text_explains_ocr_requirement():
    pdf = pymupdf.open()
    pdf.new_page()
    content = pdf.tobytes()
    pdf.close()

    with pytest.raises(ValueError, match="scanned or image-only PDF.*OCR"):
        load_file("scan.pdf", content)


def test_password_protected_pdf_is_rejected_with_clear_error():
    pdf = pymupdf.open()
    pdf.new_page().insert_text((72, 72), "Protected page")
    content = pdf.tobytes(
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        owner_pw="owner",
        user_pw="user",
    )
    pdf.close()

    with pytest.raises(ValueError, match="password-protected"):
        load_file("protected.pdf", content)


def test_csv_records_keep_row_number_metadata():
    documents = load_file("rows.csv", b"name,city\nAda,London\nGrace,Arlington\n")

    assert [document.metadata["row_number"] for document in documents] == [2, 3]
    assert all(document.metadata["file_type"] == "csv" for document in documents)


def test_same_content_has_same_id_and_different_content_has_different_id():
    first = load_file("one.txt", b"same content")[0]
    duplicate = load_file("renamed.txt", b"same content")[0]
    different = load_file("one.txt", b"different content")[0]

    assert first.metadata["document_id"] == duplicate.metadata["document_id"]
    assert first.metadata["document_id"] != different.metadata["document_id"]


@pytest.mark.parametrize(
    ("name", "content", "message"),
    [
        ("empty.txt", b"", "is empty"),
        ("blank.md", b" \n\t", "No text could be extracted"),
        ("bad.pdf", b"not a pdf", "not a readable PDF"),
        ("bad.docx", b"not a docx", "not a readable DOCX"),
        ("unsupported.zip", b"content", "Unsupported file type"),
    ],
)
def test_invalid_files_raise_clear_errors(name, content, message):
    with pytest.raises(ValueError, match=message):
        load_file(name, content)


def test_oversized_file_is_rejected(monkeypatch):
    monkeypatch.setattr(
        "ingestion.document_loader.settings",
        SimpleNamespace(max_upload_mb=1),
    )

    with pytest.raises(ValueError, match="exceeds the 1 MB per-file limit"):
        load_file("large.txt", b"x" * (1024 * 1024 + 1))


def test_upload_limit_defaults_to_50_mb_and_crawl_limit_to_20_pages(monkeypatch):
    monkeypatch.delenv("MAX_UPLOAD_MB", raising=False)
    monkeypatch.delenv("MAX_CRAWL_PAGES", raising=False)

    settings = load_settings()

    assert settings.max_upload_mb == 50
    assert settings.max_crawl_pages == 20


def test_upload_size_validation_accepts_50_mb_and_rejects_larger(monkeypatch):
    monkeypatch.setattr(
        "ingestion.document_loader.settings",
        SimpleNamespace(max_upload_mb=50),
    )

    _validate_file_size("maximum.txt", 50 * 1024 * 1024)
    with pytest.raises(ValueError, match="exceeds the 50 MB per-file limit"):
        _validate_file_size("too-large.txt", 50 * 1024 * 1024 + 1)


def test_chunk_overlap_configuration_accepts_zero(monkeypatch):
    monkeypatch.setenv("CHUNK_SIZE", "50")
    monkeypatch.setenv("CHUNK_OVERLAP", "0")

    settings = load_settings()

    assert settings.chunk_size == 50
    assert settings.chunk_overlap == 0


@pytest.mark.parametrize("value", ["nan", "inf", "-1"])
def test_web_rate_limit_rejects_non_finite_or_negative_values(monkeypatch, value):
    monkeypatch.setenv("WEB_RATE_LIMIT_SECONDS", value)

    with pytest.raises(ValueError, match="finite non-negative"):
        load_settings()


def test_chunks_preserve_document_id_and_page_metadata(monkeypatch):
    monkeypatch.setattr(
        "ingestion.chunking.settings",
        SimpleNamespace(chunk_size=30, chunk_overlap=10),
    )
    document = Document(
        page_content="alpha beta gamma delta epsilon zeta eta theta iota kappa lambda",
        metadata={"document_id": "doc-1", "page_number": 1},
    )

    chunks = split_documents([document])

    assert len(chunks) > 1
    assert all(chunk.metadata["document_id"] == "doc-1" for chunk in chunks)
    assert all(chunk.metadata["page_number"] == 1 for chunk in chunks)
    assert all(len(chunk.page_content) <= 30 for chunk in chunks)
    previous_end = chunks[0].metadata["start_index"] + len(chunks[0].page_content)
    assert chunks[1].metadata["start_index"] < previous_end


class MemoryVectorStore:
    def __init__(self):
        self.records = {}

    def get(self, where, include):
        matches = [
            (record_id, document)
            for record_id, document in self.records.items()
            if all(document.metadata.get(key) == value for key, value in where.items())
        ]
        return {
            "ids": [record_id for record_id, _ in matches],
            "metadatas": [document.metadata for _, document in matches],
        }

    def delete(self, ids):
        for record_id in ids:
            self.records.pop(record_id, None)

    def add_documents(self, documents, ids):
        self.records.update(zip(ids, documents))


def test_ingestion_skips_duplicate_and_replaces_changed_file():
    store = MemoryVectorStore()
    original = b"original document text"

    first_count = ingest_file(store, "notes.txt", original)
    first_ids = set(store.records)
    duplicate_count = ingest_file(store, "notes.txt", original)
    assert first_count > 0
    assert duplicate_count == 0
    assert set(store.records) == first_ids

    updated_count = ingest_file(store, "notes.txt", b"updated document text")
    assert updated_count > 0
    assert set(store.records).isdisjoint(first_ids)
    assert {doc.metadata["source_name"] for doc in store.records.values()} == {"notes.txt"}
