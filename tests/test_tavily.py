from types import SimpleNamespace

import pytest
import requests

import retrieval.tavily as tavily
from retrieval.tavily import WebSearchError, search_web


class FakeResponse:
    def __init__(self, payload, status_error=None):
        self.payload = payload
        self.status_error = status_error

    def raise_for_status(self):
        if self.status_error:
            raise self.status_error

    def json(self):
        return self.payload


def test_search_web_returns_deduplicated_safe_citation_passages(monkeypatch):
    monkeypatch.setattr(
        tavily,
        "settings",
        SimpleNamespace(tavily_api_key="test-key", tavily_timeout_seconds=12),
    )
    calls = []
    monkeypatch.setattr(
        tavily.requests,
        "post",
        lambda url, **kwargs: (
            calls.append((url, kwargs))
            or FakeResponse(
                {
                    "results": [
                        {
                            "title": "Guide",
                            "url": "https://example.com/guide",
                            "content": "Relevant excerpt.",
                        },
                        {
                            "title": "Duplicate",
                            "url": "https://example.com/guide",
                            "content": "Duplicate result.",
                        },
                        {
                            "title": "Unsafe",
                            "url": "javascript:alert(1)",
                            "content": "Do not include.",
                        },
                    ]
                }
            )
        ),
    )

    documents = search_web("current topic")

    assert len(documents) == 1
    assert documents[0].page_content == "Relevant excerpt."
    assert documents[0].metadata == {
        "source": "https://example.com/guide",
        "source_name": "Guide",
        "title": "Guide",
        "url": "https://example.com/guide",
        "file_type": "web",
        "source_type": "tavily",
    }
    assert calls[0][0] == tavily.TAVILY_SEARCH_URL
    assert calls[0][1]["json"]["api_key"] == "test-key"
    assert calls[0][1]["json"]["query"] == "current topic"
    assert calls[0][1]["timeout"] == 12


def test_search_web_requires_backend_api_key(monkeypatch):
    monkeypatch.setattr(
        tavily,
        "settings",
        SimpleNamespace(tavily_api_key="", tavily_timeout_seconds=10),
    )

    with pytest.raises(WebSearchError, match="TAVILY_API_KEY is not configured"):
        search_web("query")


def test_search_web_reports_timeout_without_falling_back_silently(monkeypatch):
    monkeypatch.setattr(
        tavily,
        "settings",
        SimpleNamespace(tavily_api_key="test-key", tavily_timeout_seconds=1),
    )

    def timeout(*args, **kwargs):
        raise requests.Timeout("request timed out")

    monkeypatch.setattr(tavily.requests, "post", timeout)

    with pytest.raises(WebSearchError, match="Tavily web search timed out"):
        search_web("query")


@pytest.mark.parametrize(
    ("status_code", "message"),
    [
        (401, "Tavily rejected its API key"),
        (429, "rate limit or quota was reached"),
    ],
)
def test_search_web_reports_authentication_and_quota_errors(
    monkeypatch,
    status_code,
    message,
):
    monkeypatch.setattr(
        tavily,
        "settings",
        SimpleNamespace(tavily_api_key="test-key", tavily_timeout_seconds=1),
    )
    error = requests.HTTPError(
        f"HTTP {status_code}",
        response=SimpleNamespace(status_code=status_code),
    )
    monkeypatch.setattr(
        tavily.requests,
        "post",
        lambda *args, **kwargs: FakeResponse({}, status_error=error),
    )

    with pytest.raises(WebSearchError, match=message):
        search_web("query")
