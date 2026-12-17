from types import SimpleNamespace
from urllib.parse import urlsplit

import requests
import pytest

import ingestion.loaders as website_loaders
from ingestion.loaders import load_website_documents


def _response(
    body: str = "",
    *,
    status: int = 200,
    content_type: str = "text/html; charset=utf-8",
    location: str | None = None,
) -> requests.Response:
    response = requests.Response()
    response.status_code = status
    response.headers["Content-Type"] = content_type
    if location:
        response.headers["Location"] = location
    response._content = body.encode("utf-8")
    response._content_consumed = True
    return response


@pytest.fixture
def website_environment(monkeypatch):
    monkeypatch.setattr(
        website_loaders,
        "settings",
        SimpleNamespace(
            max_web_page_mb=1,
            request_timeout_seconds=1,
            web_rate_limit_seconds=0,
            max_crawl_pages=20,
        ),
    )
    website_loaders._ROBOTS_CACHE.clear()
    website_loaders._LAST_REQUEST_BY_ORIGIN.clear()
    monkeypatch.setattr(
        website_loaders.socket,
        "getaddrinfo",
        lambda host, port: [
            (2, 1, 6, "", ("93.184.216.34", port or 443))
        ],
    )


def test_website_extracts_main_content_and_preserves_title_and_url(
    monkeypatch,
    website_environment,
):
    fetched = []

    def fake_get(url, **kwargs):
        fetched.append(url)
        if url.endswith("/robots.txt"):
            return _response(
                "User-agent: *\nDisallow: /private\n",
                content_type="text/plain",
            )
        return _response(
            "<html><head><title>Helpful guide</title><script>hidden</script></head>"
            "<body><nav>Navigation words</nav><div class='ad-banner'>Ad text</div>"
            "<main><h1>Useful facts</h1><p>Keep this paragraph.</p></main>"
            "<footer>Footer words</footer></body></html>"
        )

    monkeypatch.setattr(website_loaders.requests, "get", fake_get)
    document = load_website_documents("https://example.test/guide")[0]

    assert document.page_content == "Useful facts\nKeep this paragraph."
    assert document.metadata["title"] == "Helpful guide"
    assert document.metadata["url"] == "https://example.test/guide"
    assert fetched == [
        "https://example.test/robots.txt",
        "https://example.test/guide",
    ]


def test_optional_crawl_is_bounded_same_host_and_respects_robots(
    monkeypatch,
    website_environment,
):
    fetched = []

    def fake_get(url, **kwargs):
        fetched.append(url)
        if url.endswith("/robots.txt"):
            return _response(
                "User-agent: *\nDisallow: /private\n",
                content_type="text/plain",
            )
        path = urlsplit(url).path
        if path == "/":
            return _response(
                '<main><p>Root content</p><a href="/two">Next</a>'
                '<a href="/private">Private</a>'
                '<a href="https://elsewhere.test/skip">External</a></main>'
            )
        return _response("<main><p>Second page</p></main>")

    monkeypatch.setattr(website_loaders.requests, "get", fake_get)
    documents = load_website_documents(
        "https://example.test/",
        crawl_same_domain=True,
        max_pages=2,
    )

    assert [document.page_content for document in documents] == [
        "Root content\nNext\nPrivate\nExternal",
        "Second page",
    ]
    assert [document.metadata["url"] for document in documents] == [
        "https://example.test/",
        "https://example.test/two",
    ]
    assert "https://example.test/private" not in fetched
    assert "https://elsewhere.test/skip" not in fetched
    assert len([url for url in fetched if url.endswith("/robots.txt")]) == 1


def test_robots_disallow_root_and_private_redirect_are_rejected(
    monkeypatch,
    website_environment,
):
    fetched = []

    def blocked_get(url, **kwargs):
        fetched.append(url)
        return _response(
            "User-agent: *\nDisallow: /\n",
            content_type="text/plain",
        )

    monkeypatch.setattr(website_loaders.requests, "get", blocked_get)
    with pytest.raises(ValueError, match="robots.txt disallows"):
        load_website_documents("https://example.test/")
    assert fetched == ["https://example.test/robots.txt"]

    website_loaders._ROBOTS_CACHE.clear()
    fetched.clear()

    def redirect_get(url, **kwargs):
        fetched.append(url)
        if url.endswith("/robots.txt"):
            return _response("", status=404, content_type="text/plain")
        return _response("", status=302, location="http://127.0.0.1/admin")

    monkeypatch.setattr(website_loaders.requests, "get", redirect_get)
    with pytest.raises(ValueError, match="public IP"):
        load_website_documents("https://example.test/")
    assert fetched == [
        "https://example.test/robots.txt",
        "https://example.test/",
    ]


def test_crawl_page_limit_must_be_within_configured_cap(website_environment):
    with pytest.raises(ValueError, match="max_pages must be between"):
        load_website_documents(
            "https://example.test/",
            crawl_same_domain=True,
            max_pages=21,
        )


def test_crawl_respects_twenty_page_limit(monkeypatch, website_environment):
    fetched = []

    def fake_get(url, **kwargs):
        fetched.append(url)
        if url.endswith("/robots.txt"):
            return _response("", status=404, content_type="text/plain")
        path = urlsplit(url).path
        page_number = int(path.removeprefix("/page")) if path != "/" else 0
        page = f"<main><p>Page {page_number}</p>"
        if page_number < 20:
            page += f'<a href="/page{page_number + 1}">Next</a>'
        return _response(page + "</main>")

    monkeypatch.setattr(website_loaders.requests, "get", fake_get)
    documents = load_website_documents(
        "https://example.test/",
        crawl_same_domain=True,
        max_pages=20,
    )

    assert len(documents) == 20
    assert documents[-1].metadata["url"] == "https://example.test/page19"
    assert "https://example.test/page20" not in fetched


def test_requests_are_rate_limited_per_origin(monkeypatch, website_environment):
    clock_values = iter([100.0, 100.0, 100.5, 101.0])
    sleeps = []
    monkeypatch.setattr(
        website_loaders,
        "settings",
        SimpleNamespace(web_rate_limit_seconds=1.0),
    )
    monkeypatch.setattr(website_loaders.time, "monotonic", lambda: next(clock_values))
    monkeypatch.setattr(website_loaders.time, "sleep", sleeps.append)

    website_loaders._wait_for_rate_limit("https://example.test/one")
    website_loaders._wait_for_rate_limit("https://example.test/two")

    assert sleeps == [0.5]
