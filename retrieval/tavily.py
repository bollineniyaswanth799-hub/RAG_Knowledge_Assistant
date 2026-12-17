"""Backend-only Tavily search adapter that returns citeable document passages."""

import logging
from urllib.parse import urlsplit

import requests
from langchain_core.documents import Document

from config.settings import settings

logger = logging.getLogger(__name__)
TAVILY_SEARCH_URL = "https://api.tavily.com/search"
MAX_RESULTS = 5
MAX_EXCERPT_CHARACTERS = 3000


class WebSearchError(RuntimeError):
    """Raised when an explicitly requested web search cannot be completed."""


def _safe_http_url(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    url = value.strip()
    parsed = urlsplit(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None
    if parsed.username or parsed.password:
        return None
    return url


def search_web(query: str) -> list[Document]:
    """Search the live web and normalize results into citation-ready passages."""
    api_key = settings.tavily_api_key
    if not api_key:
        raise WebSearchError(
            "Web search is enabled, but TAVILY_API_KEY is not configured in the "
            "backend .env file. Add the key and restart the backend."
        )

    try:
        response = requests.post(
            TAVILY_SEARCH_URL,
            json={
                "api_key": api_key,
                "query": query,
                "search_depth": "basic",
                "max_results": MAX_RESULTS,
                "include_answer": False,
            },
            timeout=settings.tavily_timeout_seconds,
        )
        response.raise_for_status()
        payload = response.json()
    except requests.Timeout as exc:
        logger.warning("Tavily search timed out.")
        raise WebSearchError(
            "Tavily web search timed out. Try again or turn off Search the Web."
        ) from exc
    except requests.HTTPError as exc:
        status_code = exc.response.status_code if exc.response is not None else None
        if status_code in {401, 403}:
            message = (
                "Tavily rejected its API key. Check TAVILY_API_KEY in the backend "
                ".env file."
            )
        elif status_code == 429:
            message = (
                "Tavily's rate limit or quota was reached. Try again later; Gemini "
                "can still answer without live web results."
            )
        else:
            message = (
                "Tavily web search is temporarily unavailable. Gemini can still "
                "answer using indexed sources or general knowledge."
            )
        logger.warning("Tavily returned HTTP status %s.", status_code)
        raise WebSearchError(message) from exc
    except requests.RequestException as exc:
        logger.warning("Tavily search request failed: %s", exc)
        raise WebSearchError(
            "Tavily web search is temporarily unavailable. Try again or turn off "
            "Search the Web."
        ) from exc
    except ValueError as exc:
        logger.warning("Tavily returned invalid JSON.")
        raise WebSearchError("Tavily returned an invalid search response.") from exc

    results = payload.get("results") if isinstance(payload, dict) else None
    if not isinstance(results, list):
        raise WebSearchError("Tavily returned an invalid search response.")

    documents: list[Document] = []
    seen_urls: set[str] = set()
    for result in results:
        if not isinstance(result, dict):
            continue
        url = _safe_http_url(result.get("url"))
        title = result.get("title")
        excerpt = result.get("content")
        if (
            not url
            or url in seen_urls
            or not isinstance(title, str)
            or not title.strip()
            or not isinstance(excerpt, str)
            or not excerpt.strip()
        ):
            continue
        seen_urls.add(url)
        title = title.strip()[:300]
        excerpt = excerpt.strip()[:MAX_EXCERPT_CHARACTERS]
        documents.append(
            Document(
                page_content=excerpt,
                metadata={
                    "source": url,
                    "source_name": title,
                    "title": title,
                    "url": url,
                    "file_type": "web",
                    "source_type": "tavily",
                },
            )
        )
    return documents
