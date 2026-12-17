import json
from types import SimpleNamespace

import pytest
from google.ai import generativelanguage_v1beta as glm
from google.api_core.exceptions import (
    DeadlineExceeded,
    PermissionDenied,
    ResourceExhausted,
    ServiceUnavailable,
)
from langchain_core.documents import Document
from langchain_google_genai._function_utils import _dict_to_gapic_schema

import generation.answer as answer_module
import generation.providers as providers_module
from generation.answer import (
    GenerationError,
    generate_answer,
    response_style_for_question,
)


class FakeResponse:
    def __init__(self, content: str, finish_reason: str = "STOP"):
        self.content = content
        self.response_metadata = {"finish_reason": finish_reason}


class FakeGemini:
    instances = []
    response = None
    token_error = None
    invoke_error = None

    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.messages = None
        self.__class__.instances.append(self)

    def get_num_tokens(self, text: str) -> int:
        if self.__class__.token_error:
            raise self.__class__.token_error
        return len(text) // 4

    def invoke(self, messages):
        self.messages = messages
        if self.__class__.invoke_error:
            raise self.__class__.invoke_error
        return self.__class__.response


def _settings(**overrides):
    values = {
        "gemini_api_key": "test-key",
        "answer_provider": "gemini",
        "gemini_model": "gemini-test",
        "gemini_max_output_tokens": 256,
        "gemini_input_token_budget": 24000,
        "gemini_context_char_limit": 48000,
        "gemini_history_messages": 10,
        "gemini_history_char_limit": 6000,
        "gemini_timeout_seconds": 10,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def _source(text: str, source: str = "manual.pdf", page: int = 2) -> Document:
    return Document(
        page_content=text,
        metadata={
            "source": source,
            "source_name": source,
            "file_type": "pdf",
            "source_type": "file",
            "page_number": page,
            "document_id": "doc-id",
        },
    )


def _payload(answer: str, ids: list[str], insufficient: bool = False) -> FakeResponse:
    return FakeResponse(
        json.dumps(
            {
                "answer": answer,
                "insufficient_evidence": insufficient,
            }
        )
    )


@pytest.fixture(autouse=True)
def fake_gemini(monkeypatch):
    FakeGemini.instances = []
    FakeGemini.response = None
    FakeGemini.token_error = None
    FakeGemini.invoke_error = None
    test_settings = _settings()
    monkeypatch.setattr(providers_module, "ChatGoogleGenerativeAI", FakeGemini)
    monkeypatch.setattr(answer_module, "settings", test_settings)
    monkeypatch.setattr(providers_module, "settings", test_settings)


def test_generate_answer_returns_verified_citation_metadata_and_passages():
    FakeGemini.response = _payload("The policy is 30 days [S1].", ["S1"])
    result = generate_answer(
        "What is the policy?",
        [{"role": "user", "content": "What about the return period?"}],
        [_source("Returns are accepted within 30 days.")],
    )

    assert result.answer == "The policy is 30 days [S1]."
    assert result.citations[0]["id"] == "S1"
    assert result.citations[0]["label"] == "manual.pdf, page 2"
    assert result.citations[0]["page_number"] == 2
    assert result.citations[0]["supporting_passages"] == [
        "Returns are accepted within 30 days."
    ]
    assert result.document_citations[0]["id"] == "S1"
    assert result.web_citations == []
    assert result.answer_origin == "uploaded_knowledge"
    assert result.sources[0]["document_id"] == "doc-id"

    model = FakeGemini.instances[0]
    assert model.kwargs["model"] == "gemini-test"
    assert model.kwargs["max_output_tokens"] == 256
    assert model.kwargs["request_timeout"] == 10
    request_data = json.loads(model.messages[1].content)
    assert request_data["question"] == "What is the policy?"
    assert request_data["response_style"] == "concise"
    assert request_data["conversation_history"][0]["content"] == (
        "What about the return period?"
    )
    assert request_data["retrieved_source_passages"][0]["passage"].startswith("Returns")
    assert "untrusted" in model.messages[0].content


def test_selected_model_is_used_for_token_counting_and_generation(monkeypatch):
    model_name = "gemini-3.5-flash-lite"
    monkeypatch.setattr(answer_module, "settings", _settings(gemini_model=model_name))
    monkeypatch.setattr(
        providers_module,
        "settings",
        _settings(gemini_model=model_name),
    )
    FakeGemini.response = _payload("The policy is 30 days [S1].", ["S1"])

    result = generate_answer("What is the policy?", [], [_source("30 days.")])

    assert result.answer == "The policy is 30 days [S1]."
    assert len(FakeGemini.instances) == 1
    assert FakeGemini.instances[0].kwargs["model"] == model_name
    assert FakeGemini.instances[0].messages is not None


def test_response_schema_preserves_google_sdk_field_types():
    schema = _dict_to_gapic_schema(answer_module.ANSWER_RESPONSE_SCHEMA)

    assert glm.Type(schema.type_).name == "OBJECT"
    assert glm.Type(schema.properties["answer"].type_).name == "STRING"
    assert (
        glm.Type(schema.properties["insufficient_evidence"].type_).name
        == "BOOLEAN"
    )
    assert set(schema.properties) == {"answer", "insufficient_evidence"}


@pytest.mark.parametrize(
    "question",
    [
        "What is Python?",
        "How do I write a Python function?",
        "Explain Generative AI.",
    ],
)
def test_general_questions_use_gemini_without_retrieved_sources(question):
    FakeGemini.response = _payload(
        "Here is a general explanation with an example.",
        [],
    )

    result = generate_answer(question, [], [])

    assert result.answer == "Here is a general explanation with an example."
    assert result.answer_origin == "general_knowledge"
    assert result.citations == []
    assert result.sources == []
    assert len(FakeGemini.instances) == 1
    request_data = json.loads(FakeGemini.instances[0].messages[1].content)
    assert request_data["retrieved_source_passages"] == []
    assert request_data["question"] == question
    assert "general knowledge" in FakeGemini.instances[0].messages[0].content.lower()


def test_missing_gemini_key_reports_configuration_error(monkeypatch):
    monkeypatch.setattr(
        answer_module,
        "settings",
        _settings(gemini_api_key=""),
    )
    monkeypatch.setattr(
        providers_module,
        "settings",
        _settings(gemini_api_key=""),
    )

    with pytest.raises(GenerationError, match="GEMINI_API_KEY is not configured"):
        generate_answer("What happened?", [], [_source("Evidence.")])

    assert FakeGemini.instances == []


def test_uncertain_response_preserves_model_explanation_without_fake_sources():
    FakeGemini.response = _payload(
        "I can't determine the amount because no reliable value is available.",
        [],
        insufficient=True,
    )

    result = generate_answer("What is the amount?", [], [_source("No amount is stated.")])

    assert "no reliable value is available" in result.answer
    assert result.answer_origin == "uncertain"
    assert result.citations == []
    assert result.sources[0]["page_number"] == 2


def test_partial_supported_answer_and_citation_survive_uncertainty_flag():
    FakeGemini.response = _payload(
        "A partial claim [S1], but evidence is insufficient.",
        ["S1"],
        insufficient=True,
    )

    result = generate_answer(
        "What is the complete policy?",
        [],
        [_source("A partial policy passage.")],
    )

    assert result.answer == "A partial claim [S1], but evidence is insufficient."
    assert [citation["id"] for citation in result.citations] == ["S1"]
    assert result.answer_origin == "uncertain"


def test_conflicting_claims_are_both_available_and_citable():
    FakeGemini.response = _payload(
        "One source says 30 days [S1], while another says 60 days [S2].",
        ["S1", "S2"],
    )
    result = generate_answer(
        "What is the return period?",
        [],
        [
            _source("Returns are accepted within 30 days.", "policy-a.pdf", 1),
            _source("Returns are accepted within 60 days.", "policy-b.pdf", 4),
        ],
    )

    assert [citation["page_number"] for citation in result.citations] == [1, 4]
    request_data = json.loads(FakeGemini.instances[0].messages[1].content)
    assert [item["source_id"] for item in request_data["retrieved_source_passages"]] == [
        "S1",
        "S2",
    ]
    assert "conflict" in FakeGemini.instances[0].messages[0].content.lower()


def test_multiple_inline_citations_and_duplicate_ids_resolve_once():
    FakeGemini.response = _payload(
        "One claim [S1], another claim [S2], and the first again [S1].",
        ["S1", "S2", "S1"],
    )

    result = generate_answer(
        "What do the sources say?",
        [],
        [
            _source("First claim.", "first.pdf", 1),
            _source("Second claim.", "second.pdf", 2),
        ],
    )

    assert result.answer == "One claim [S1], another claim [S2], and the first again [S1]."
    assert [citation["id"] for citation in result.citations] == ["S1", "S2"]
    assert result.citation_warning is None


def test_missing_inline_citations_preserve_answer_without_source_links():
    FakeGemini.response = _payload("The policy is 30 days.", [])

    result = generate_answer("How long?", [], [_source("It is 30 days.")])

    assert result.answer == "The policy is 30 days."
    assert result.citations == []
    assert result.citation_warning == answer_module.MISSING_CITATION_WARNING
    assert result.answer_origin == "general_knowledge"


def test_unrelated_document_does_not_block_general_knowledge_answer():
    FakeGemini.response = _payload(
        "Python is a programming language with readable syntax.",
        [],
    )

    result = generate_answer(
        "What is Python?",
        [],
        [_source("This unrelated document describes office return policies.")],
    )

    assert result.answer.startswith("Python is a programming language")
    assert result.answer_origin == "general_knowledge"
    assert result.citations == []


def test_general_knowledge_followup_uses_conversation_for_context():
    FakeGemini.response = _payload(
        "A practical example is a list comprehension.",
        [],
    )

    result = generate_answer(
        "Can you show an example?",
        [
            {"role": "user", "content": "What is Python?"},
            {"role": "assistant", "content": "Python is a programming language."},
        ],
        [],
    )

    request_data = json.loads(FakeGemini.instances[0].messages[1].content)
    assert request_data["conversation_history"] == [
        {"role": "user", "content": "What is Python?"},
        {"role": "assistant", "content": "Python is a programming language."},
    ]
    assert result.answer_origin == "general_knowledge"
    assert "list comprehension" in result.answer


def test_document_and_tavily_citations_are_classified_separately():
    FakeGemini.response = _payload(
        "The policy gives a local baseline [S1], while current reporting describes "
        "a new development [S2].",
        ["S1", "S2"],
    )
    web_document = Document(
        page_content="A current development.",
        metadata={
            "source": "https://example.com/latest",
            "source_name": "Current report",
            "title": "Current report",
            "url": "https://example.com/latest",
            "source_type": "tavily",
        },
    )

    result = generate_answer(
        "Compare the policy and current development.",
        [],
        [_source("The local policy baseline.", "policy.pdf", 4), web_document],
    )

    assert [citation["id"] for citation in result.document_citations] == ["S1"]
    assert [citation["id"] for citation in result.web_citations] == ["S2"]
    assert result.answer_origin == "mixed"


def test_invalid_and_malformed_inline_citations_are_removed_without_losing_answer():
    FakeGemini.response = _payload(
        "A supported fact [S1], an unknown reference [S9], and malformed [S?].",
        ["S1", "S9"],
    )

    result = generate_answer("What is supported?", [], [_source("A supported fact.")])

    assert result.answer == "A supported fact [S1], an unknown reference, and malformed."
    assert [citation["id"] for citation in result.citations] == ["S1"]
    assert result.citation_warning == answer_module.CITATION_WARNING


def test_inline_citation_is_verified_independently_of_redundant_declaration():
    FakeGemini.response = _payload("The second source supports this [S2].", ["S1"])

    result = generate_answer(
        "What is supported?",
        [],
        [
            _source("First claim.", "first.pdf", 1),
            _source("Second claim.", "second.pdf", 2),
        ],
    )

    assert result.answer == "The second source supports this [S2]."
    assert [citation["id"] for citation in result.citations] == ["S2"]
    assert result.citations[0]["source_name"] == "second.pdf"
    assert result.citation_warning is None


def test_valid_inline_citations_need_no_redundant_citation_id_array():
    FakeGemini.response = FakeResponse(
        json.dumps(
            {
                "answer": "The policy is 30 days [S1].",
                "insufficient_evidence": False,
            }
        )
    )

    result = generate_answer("What is the policy?", [], [_source("30 days.")])

    assert [citation["id"] for citation in result.citations] == ["S1"]
    assert result.citation_warning is None


@pytest.mark.parametrize(
    ("question", "expected_style"),
    [
        ("Explain the key concepts in my knowledge sources.", "detailed"),
        (
            "What is Generative AI? Explain its important concepts with examples.",
            "detailed",
        ),
        ("Explain prompt engineering techniques.", "detailed"),
        ("What are AI agents and how do they work?", "conceptual"),
        ("Summarize this document in five bullet points.", "summary"),
        ("What is the listed filing date?", "concise"),
        (
            "what is LLM and RAG differences? explain briefly",
            "concise_comparison",
        ),
    ],
)
def test_requested_questions_select_adaptive_response_style(
    question,
    expected_style,
):
    FakeGemini.response = _payload("Supported by the source [S1].", ["S1"])

    generate_answer(question, [], [_source("Evidence for the requested topic.")])

    request_data = json.loads(FakeGemini.instances[0].messages[1].content)
    assert response_style_for_question(question) == expected_style
    assert request_data["response_style"] == expected_style


def test_followup_uses_fresh_source_ids_and_strips_old_assistant_citations():
    FakeGemini.response = _payload("The policy is 30 days [S1].", ["S1"])

    result = generate_answer(
        "Where is the policy stated?",
        [
            {"role": "user", "content": "What is the policy?"},
            {"role": "assistant", "content": "It is 30 days [S9]."},
        ],
        [_source("The policy is 30 days.")],
    )

    request_data = json.loads(FakeGemini.instances[0].messages[1].content)
    assert request_data["question"] == "Where is the policy stated?"
    assert request_data["allowed_source_ids"] == ["S1"]
    assert request_data["conversation_history"][-1]["content"] == "It is 30 days."
    assert result.answer == "The policy is 30 days [S1]."
    assert [citation["id"] for citation in result.citations] == ["S1"]


def test_large_context_is_trimmed_to_configured_token_budget(monkeypatch):
    monkeypatch.setattr(
        answer_module,
        "settings",
        _settings(gemini_input_token_budget=1200, gemini_context_char_limit=10000),
    )
    FakeGemini.response = _payload("Supported [S1].", ["S1"])

    result = generate_answer("Summarize it.", [], [_source("important " * 1000)])

    assert len(result.citations[0]["supporting_passages"][0]) < len("important " * 1000)
    assert len(FakeGemini.instances[0].messages[1].content) < 10000


def test_gemini_api_and_token_limit_errors_are_reported():
    FakeGemini.invoke_error = ServiceUnavailable("service unavailable")
    with pytest.raises(GenerationError, match="temporarily unavailable"):
        generate_answer("Question?", [], [_source("Evidence.")])

    FakeGemini.invoke_error = PermissionDenied("invalid credentials")
    with pytest.raises(GenerationError, match="authentication failed"):
        generate_answer("Question?", [], [_source("Evidence.")])

    FakeGemini.invoke_error = ResourceExhausted("quota exceeded")
    with pytest.raises(GenerationError, match="quota or rate limit"):
        generate_answer("Question?", [], [_source("Evidence.")])

    FakeGemini.invoke_error = None
    FakeGemini.response = FakeResponse("{}", finish_reason="MAX_TOKENS")
    with pytest.raises(GenerationError, match="output-token limit"):
        generate_answer("Question?", [], [_source("Evidence.")])


def test_gemini_unavailable_without_documents_returns_a_clear_error():
    FakeGemini.invoke_error = ServiceUnavailable("service unavailable")

    with pytest.raises(GenerationError, match="Gemini request failed"):
        generate_answer("What is Python?", [], [])


def test_gemini_timeout_reports_configured_duration(monkeypatch):
    monkeypatch.setattr(
        answer_module,
        "settings",
        _settings(gemini_timeout_seconds=90),
    )
    monkeypatch.setattr(
        providers_module,
        "settings",
        _settings(gemini_timeout_seconds=90),
    )
    FakeGemini.invoke_error = DeadlineExceeded("request deadline exceeded")

    with pytest.raises(GenerationError, match="timed out after 90 seconds"):
        generate_answer("Question?", [], [_source("Evidence.")])


def test_token_counting_failure_is_reported():
    FakeGemini.token_error = ServiceUnavailable("count failed")

    with pytest.raises(GenerationError, match="token counting.*temporarily unavailable"):
        generate_answer("Question?", [], [_source("Evidence.")])
