import pytest

from ingestion.loaders import _validate_public_url, load_file


def test_csv_rows_keep_source_row_numbers():
    documents = load_file(
        "records.csv",
        b"name,city\nAda,London\nGrace,Arlington\n",
    )

    assert [document.metadata["row_number"] for document in documents] == [2, 3]
    assert "name: Ada" in documents[0].page_content


def test_text_file_preserves_source_metadata():
    documents = load_file("notes.md", b"# Notes\nSome useful text.")

    assert documents[0].metadata["source"] == "notes.md"
    assert documents[0].page_content.startswith("# Notes")


def test_unsupported_file_type_is_rejected():
    with pytest.raises(ValueError, match="Unsupported file type"):
        load_file("archive.zip", b"content")


def test_private_website_address_is_rejected_without_fetching():
    with pytest.raises(ValueError, match="public IP"):
        _validate_public_url("http://127.0.0.1/internal")
