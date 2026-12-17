import json

from langchain_core.documents import Document

from utils.citations import build_citation_context


def test_citations_include_pdf_page_and_web_url():
    documents = [
        Document(
            page_content="A useful fact.",
            metadata={"source": "guide.pdf", "page_number": 3},
        ),
        Document(
            page_content="Another fact.",
            metadata={
                "source": "https://example.com/guide",
                "source_type": "url",
                "url": "https://example.com/guide",
                "title": "Online Guide",
            },
        ),
    ]

    context, citations = build_citation_context(documents)
    passages = [json.loads(line) for line in context.splitlines()]

    assert passages == [
        {"source_id": "S1", "source_type": "document", "passage": "A useful fact."},
        {"source_id": "S2", "source_type": "url", "passage": "Another fact."},
    ]
    assert citations[0]["label"] == "guide.pdf, page 3"
    assert citations[0]["page_number"] == 3
    assert citations[0]["supporting_passages"] == ["A useful fact."]
    assert citations[1]["url"] == "https://example.com/guide"


def test_context_budget_citations_only_include_included_passages():
    documents = [
        Document(
            page_content="A" * 100,
            metadata={"source": "guide.pdf", "page_number": 1},
        ),
        Document(
            page_content="A second passage.",
            metadata={"source": "notes.txt"},
        ),
    ]

    context, citations = build_citation_context(documents, max_chars=70)
    passage = json.loads(context)

    assert len(context) <= 70
    assert len(citations) == 1
    assert citations[0]["supporting_passages"] == [passage["passage"]]
    assert len(passage["passage"]) < 100


def test_source_ids_group_chunks_but_keep_same_named_documents_distinct():
    documents = [
        Document(
            page_content="First chunk.",
            metadata={
                "source": "guide.pdf",
                "source_name": "guide.pdf",
                "source_type": "file",
                "document_id": "document-a",
            },
        ),
        Document(
            page_content="Another chunk from the same document.",
            metadata={
                "source": "guide.pdf",
                "source_name": "guide.pdf",
                "source_type": "file",
                "document_id": "document-a",
            },
        ),
        Document(
            page_content="A different upload with the same filename.",
            metadata={
                "source": "guide.pdf",
                "source_name": "guide.pdf",
                "source_type": "file",
                "document_id": "document-b",
            },
        ),
    ]

    context, citations = build_citation_context(documents)
    passages = [json.loads(line) for line in context.splitlines()]

    assert [passage["source_id"] for passage in passages] == ["S1", "S1", "S2"]
    assert [citation["source_type"] for citation in citations] == [
        "file",
        "file",
    ]
    assert [citation["document_id"] for citation in citations] == [
        "document-a",
        "document-b",
    ]
    assert citations[0]["supporting_passages"] == [
        "First chunk.",
        "Another chunk from the same document.",
    ]
