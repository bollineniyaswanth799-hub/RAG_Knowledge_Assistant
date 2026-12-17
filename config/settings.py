"""Environment-backed application settings."""

from dataclasses import dataclass
import math
import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
load_dotenv(PROJECT_ROOT / ".env")


def _positive_int(name: str, default: int) -> int:
    value = int(os.getenv(name, str(default)))
    if value <= 0:
        raise ValueError(f"{name} must be a positive integer.")
    return value


def _non_negative_int(name: str, default: int) -> int:
    value = int(os.getenv(name, str(default)))
    if value < 0:
        raise ValueError(f"{name} must be a non-negative integer.")
    return value


def _non_negative_float(name: str, default: float) -> float:
    value = float(os.getenv(name, str(default)))
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be a finite non-negative number.")
    return value


@dataclass(frozen=True)
class Settings:
    answer_provider: str
    gemini_api_key: str
    gemini_model: str
    gemini_max_output_tokens: int
    gemini_input_token_budget: int
    gemini_context_char_limit: int
    gemini_history_messages: int
    gemini_history_char_limit: int
    gemini_timeout_seconds: int
    tavily_api_key: str
    tavily_timeout_seconds: int
    embedding_model: str
    chunk_size: int
    chunk_overlap: int
    retrieval_k: int
    retrieval_k_detailed: int
    max_upload_mb: int
    max_web_page_mb: int
    request_timeout_seconds: int
    web_rate_limit_seconds: float
    max_crawl_pages: int
    chroma_directory: Path
    sqlite_path: Path


def load_settings() -> Settings:
    answer_provider = os.getenv("ANSWER_PROVIDER", "gemini").strip().lower()
    if answer_provider != "gemini":
        raise ValueError(
            "Unsupported ANSWER_PROVIDER. The configured provider is not installed."
        )
    gemini_model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
    embedding_model = os.getenv(
        "EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL
    ).strip()
    if not gemini_model:
        raise ValueError("GEMINI_MODEL must not be empty.")
    if not embedding_model:
        raise ValueError("EMBEDDING_MODEL must not be empty.")

    chunk_size = _positive_int("CHUNK_SIZE", 1000)
    chunk_overlap = _non_negative_int("CHUNK_OVERLAP", 150)
    if chunk_overlap >= chunk_size:
        raise ValueError("CHUNK_OVERLAP must be smaller than CHUNK_SIZE.")
    retrieval_k = _positive_int("RETRIEVAL_K", 5)
    retrieval_k_detailed = _positive_int(
        "RETRIEVAL_K_DETAILED",
        max(retrieval_k, 8),
    )
    if retrieval_k_detailed < retrieval_k:
        raise ValueError("RETRIEVAL_K_DETAILED must be at least RETRIEVAL_K.")

    return Settings(
        answer_provider=answer_provider,
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        gemini_model=gemini_model,
        gemini_max_output_tokens=_positive_int("GEMINI_MAX_OUTPUT_TOKENS", 4096),
        gemini_input_token_budget=_positive_int("GEMINI_INPUT_TOKEN_BUDGET", 24000),
        gemini_context_char_limit=_positive_int("GEMINI_CONTEXT_CHAR_LIMIT", 48000),
        gemini_history_messages=_non_negative_int("GEMINI_HISTORY_MESSAGES", 10),
        gemini_history_char_limit=_positive_int("GEMINI_HISTORY_CHAR_LIMIT", 6000),
        gemini_timeout_seconds=_positive_int("GEMINI_TIMEOUT_SECONDS", 90),
        tavily_api_key=os.getenv("TAVILY_API_KEY", "").strip(),
        tavily_timeout_seconds=_positive_int("TAVILY_TIMEOUT_SECONDS", 15),
        embedding_model=embedding_model,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        retrieval_k=retrieval_k,
        retrieval_k_detailed=retrieval_k_detailed,
        max_upload_mb=_positive_int("MAX_UPLOAD_MB", 50),
        max_web_page_mb=_positive_int("MAX_WEB_PAGE_MB", 5),
        request_timeout_seconds=_positive_int("REQUEST_TIMEOUT_SECONDS", 15),
        web_rate_limit_seconds=_non_negative_float("WEB_RATE_LIMIT_SECONDS", 1.0),
        max_crawl_pages=_positive_int("MAX_CRAWL_PAGES", 20),
        chroma_directory=Path(
            os.getenv("CHROMA_DIRECTORY", str(PROJECT_ROOT / "data" / "chroma"))
        ),
        sqlite_path=Path(
            os.getenv("SQLITE_PATH", str(PROJECT_ROOT / "data" / "conversations.sqlite3"))
        ),
    )


settings = load_settings()
