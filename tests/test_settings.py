import pytest

from config.settings import load_settings


def test_generation_and_detailed_retrieval_defaults(monkeypatch):
    monkeypatch.delenv("GEMINI_MAX_OUTPUT_TOKENS", raising=False)
    monkeypatch.delenv("GEMINI_TIMEOUT_SECONDS", raising=False)
    monkeypatch.delenv("ANSWER_PROVIDER", raising=False)
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    monkeypatch.delenv("TAVILY_TIMEOUT_SECONDS", raising=False)
    monkeypatch.setenv("RETRIEVAL_K", "5")
    monkeypatch.delenv("RETRIEVAL_K_DETAILED", raising=False)

    settings = load_settings()

    assert settings.gemini_max_output_tokens == 4096
    assert settings.gemini_timeout_seconds == 90
    assert settings.answer_provider == "gemini"
    assert settings.tavily_api_key == ""
    assert settings.tavily_timeout_seconds == 15
    assert settings.retrieval_k == 5
    assert settings.retrieval_k_detailed == 8


def test_detailed_retrieval_can_be_configured(monkeypatch):
    monkeypatch.setenv("RETRIEVAL_K", "5")
    monkeypatch.setenv("RETRIEVAL_K_DETAILED", "10")

    assert load_settings().retrieval_k_detailed == 10


def test_detailed_retrieval_cannot_be_lower_than_default_top_k(monkeypatch):
    monkeypatch.setenv("RETRIEVAL_K", "5")
    monkeypatch.setenv("RETRIEVAL_K_DETAILED", "4")

    with pytest.raises(ValueError, match="at least RETRIEVAL_K"):
        load_settings()


def test_gemini_model_defaults_to_current_flash_lite(monkeypatch):
    monkeypatch.delenv("GEMINI_MODEL", raising=False)

    assert load_settings().gemini_model == "gemini-3.5-flash-lite"


def test_gemini_model_can_be_overridden_by_environment(monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL", "custom-gemini-model")

    assert load_settings().gemini_model == "custom-gemini-model"


def test_unsupported_answer_provider_fails_clearly(monkeypatch):
    monkeypatch.setenv("ANSWER_PROVIDER", "unknown")

    with pytest.raises(ValueError, match="Unsupported ANSWER_PROVIDER"):
        load_settings()
