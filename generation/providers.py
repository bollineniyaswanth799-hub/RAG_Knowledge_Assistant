"""Provider boundary for grounded answer generation."""

from typing import Any, Protocol

from google.api_core.exceptions import (
    DeadlineExceeded,
    GoogleAPIError,
    PermissionDenied,
    ResourceExhausted,
    ServiceUnavailable,
    TooManyRequests,
    Unauthenticated,
)
from langchain_core.messages import BaseMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_google_genai.chat_models import GoogleGenerativeAIError

from config.settings import settings
from generation.answer_schema import ANSWER_RESPONSE_SCHEMA


class AnswerProviderError(RuntimeError):
    """A provider-specific failure expressed at the answer-generation boundary."""


class AnswerProvider(Protocol):
    def count_tokens(self, text: str) -> int: ...

    def generate(self, messages: list[BaseMessage]) -> Any: ...


def _gemini_error_message(operation: str, exc: Exception) -> str:
    if isinstance(exc, (Unauthenticated, PermissionDenied)):
        return (
            f"Gemini authentication failed during {operation}. "
            "Check GEMINI_API_KEY and confirm the key has Gemini API access."
        )
    if isinstance(exc, (ResourceExhausted, TooManyRequests)):
        return (
            f"Gemini quota or rate limit reached during {operation}. "
            "Check the Google AI project quota and try again later."
        )
    if isinstance(exc, (DeadlineExceeded, TimeoutError)):
        return (
            f"Gemini {operation} timed out after "
            f"{settings.gemini_timeout_seconds} seconds. "
            "Check the network connection and try again."
        )
    if isinstance(exc, ServiceUnavailable):
        return (
            f"Gemini {operation} failed because the service is temporarily unavailable. "
            "Check the network connection and try again."
        )
    return f"Gemini {operation} failed: {exc}"


class GeminiAnswerProvider:
    """Gemini adapter implementing the provider-neutral generation interface."""

    def __init__(self) -> None:
        if not settings.gemini_api_key:
            raise AnswerProviderError(
                "GEMINI_API_KEY is not configured. Add it to the backend .env file."
            )
        self._model = ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            google_api_key=settings.gemini_api_key,
            temperature=0,
            max_output_tokens=settings.gemini_max_output_tokens,
            request_timeout=settings.gemini_timeout_seconds,
            retries=2,
            response_mime_type="application/json",
            response_schema=ANSWER_RESPONSE_SCHEMA,
        )

    def count_tokens(self, text: str) -> int:
        try:
            return self._model.get_num_tokens(text)
        except (GoogleAPIError, GoogleGenerativeAIError, TimeoutError) as exc:
            raise AnswerProviderError(
                _gemini_error_message("token counting", exc)
            ) from exc

    def generate(self, messages: list[BaseMessage]) -> Any:
        try:
            return self._model.invoke(messages)
        except (GoogleAPIError, GoogleGenerativeAIError, TimeoutError) as exc:
            detail = str(exc)
            if any(
                marker in detail.lower()
                for marker in (
                    "too many tokens",
                    "token limit",
                    "context length",
                    "prompt is too long",
                )
            ):
                raise AnswerProviderError(
                    "Gemini rejected the request for exceeding its token limit. "
                    "Reduce retrieved context or increase the input budget."
                ) from exc
            raise AnswerProviderError(_gemini_error_message("request", exc)) from exc


def create_answer_provider() -> AnswerProvider:
    """Create the configured answer provider without coupling retrieval to an SDK."""
    if settings.answer_provider == "gemini":
        return GeminiAnswerProvider()
    raise AnswerProviderError(
        f"Answer provider {settings.answer_provider!r} is not available."
    )
