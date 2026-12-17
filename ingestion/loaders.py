"""Text extraction for supported local files and public web pages."""

import ipaddress
import re
import socket
import threading
import time
from collections import deque
from urllib.robotparser import RobotFileParser
from urllib.parse import urljoin, urlsplit, urlunsplit

import requests
from bs4 import BeautifulSoup
from langchain_core.documents import Document

from config.settings import settings
from ingestion.document_loader import load_file
from utils.identifiers import source_document_id

REDIRECT_STATUSES = {301, 302, 303, 307, 308}
MAX_REDIRECTS = 5
USER_AGENT = "AI-Knowledge-Assistant/1.0"
_RATE_LIMIT_LOCK = threading.Lock()
_LAST_REQUEST_BY_ORIGIN: dict[str, float] = {}
_ROBOTS_CACHE: dict[str, RobotFileParser] = {}
_NON_CONTENT_CLASS = re.compile(
    r"(?:^|[-_])(ad|ads|advert|advertisement|promo|social|cookie|banner|"
    r"navigation|nav|menu|footer|header|sidebar|subscribe)(?:$|[-_])",
    re.IGNORECASE,
)


def _origin(url: str) -> str:
    parts = urlsplit(url)
    host = parts.hostname or ""
    port = parts.port
    default_port = 443 if parts.scheme == "https" else 80
    authority = host if port in {None, default_port} else f"{host}:{port}"
    return f"{parts.scheme}://{authority}"


def _validate_public_url(url: str) -> str:
    """Normalize an HTTP(S) URL and reject hosts that resolve to non-public IPs."""
    try:
        parts = urlsplit(url.strip())
        if parts.scheme.lower() not in {"http", "https"} or not parts.hostname:
            raise ValueError("Only absolute HTTP and HTTPS URLs are accepted.")
        if parts.username or parts.password:
            raise ValueError("URLs containing embedded credentials are not accepted.")
        host = parts.hostname
        port = parts.port
    except ValueError as exc:
        raise ValueError(f"Invalid website URL: {exc}") from exc

    try:
        literal_ip = ipaddress.ip_address(host)
        addresses = [literal_ip]
    except ValueError:
        try:
            addresses = [
                ipaddress.ip_address(result[4][0])
                for result in socket.getaddrinfo(host, port or (443 if parts.scheme == "https" else 80))
            ]
        except socket.gaierror as exc:
            raise ValueError(f"Could not resolve website host: {host}") from exc

    if not addresses or any(not address.is_global for address in addresses):
        raise ValueError("Website URLs must resolve only to public IP addresses.")

    return urlunsplit((parts.scheme.lower(), parts.netloc, parts.path or "/", parts.query, ""))


def _wait_for_rate_limit(url: str) -> None:
    origin = _origin(url)
    delay = settings.web_rate_limit_seconds
    with _RATE_LIMIT_LOCK:
        now = time.monotonic()
        wait = delay - (now - _LAST_REQUEST_BY_ORIGIN.get(origin, 0.0))
        if wait > 0:
            time.sleep(wait)
        _LAST_REQUEST_BY_ORIGIN[origin] = time.monotonic()


def _request_public_url(
    url: str,
    *,
    respect_robots: bool = False,
) -> tuple[requests.Response, str]:
    """Fetch without automatic redirects so every destination is revalidated."""
    current_url = url
    for redirect_count in range(MAX_REDIRECTS + 1):
        current_url = _validate_public_url(current_url)
        if respect_robots and not _robots_parser(current_url).can_fetch(
            USER_AGENT, current_url
        ):
            raise ValueError(f"Website robots.txt disallows indexing {current_url}.")
        _wait_for_rate_limit(current_url)
        response = requests.get(
            current_url,
            headers={"User-Agent": USER_AGENT},
            timeout=settings.request_timeout_seconds,
            allow_redirects=False,
            stream=True,
        )
        if response.status_code in REDIRECT_STATUSES:
            location = response.headers.get("Location")
            response.close()
            if not location or redirect_count == MAX_REDIRECTS:
                raise ValueError("Website returned an invalid or excessive redirect chain.")
            current_url = urljoin(current_url, location)
            continue
        return response, current_url

    raise ValueError("Website returned an excessive redirect chain.")


def _read_limited_response(response: requests.Response, maximum_bytes: int) -> bytes:
    chunks = []
    total_bytes = 0
    for chunk in response.iter_content(chunk_size=65536):
        total_bytes += len(chunk)
        if total_bytes > maximum_bytes:
            raise ValueError("Website response exceeds the configured size limit.")
        chunks.append(chunk)
    return b"".join(chunks)


def _robots_parser(url: str) -> RobotFileParser:
    origin = _origin(url)
    cached = _ROBOTS_CACHE.get(origin)
    if cached is not None:
        return cached

    parser = RobotFileParser()
    robots_url = f"{origin}/robots.txt"
    try:
        response, final_url = _request_public_url(robots_url)
        with response:
            if response.status_code == 404:
                parser.parse([])
            elif response.status_code >= 400:
                raise ValueError(
                    f"Could not safely read robots.txt for {origin} "
                    f"(HTTP {response.status_code})."
                )
            else:
                body = _read_limited_response(
                    response,
                    min(settings.max_web_page_mb * 1024 * 1024, 512 * 1024),
                )
                parser.set_url(final_url)
                if _origin(final_url) != origin:
                    raise ValueError(
                        f"robots.txt for {origin} redirected to a different host."
                    )
                parser.parse(body.decode("utf-8", errors="replace").splitlines())
    except requests.RequestException as exc:
        raise ValueError(f"Could not read robots.txt for {origin}: {exc}") from exc

    _ROBOTS_CACHE[origin] = parser
    return parser


def _page_document(url: str) -> tuple[Document, list[str]]:
    response, final_url = _request_public_url(url, respect_robots=True)
    try:
        response.raise_for_status()
        content_type = response.headers.get("Content-Type", "").lower()
        if "text/html" not in content_type and "application/xhtml+xml" not in content_type:
            raise ValueError("Website URL did not return an HTML page.")
        maximum_bytes = settings.max_web_page_mb * 1024 * 1024
        soup = BeautifulSoup(_read_limited_response(response, maximum_bytes), "html.parser")
    finally:
        response.close()

    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    for element in soup(["script", "style", "noscript", "svg", "nav", "footer", "header", "aside", "form"]):
        element.decompose()
    for element in soup.find_all(True):
        role = (element.get("role") or "").lower()
        class_names = element.get("class") or []
        element_id = element.get("id") or ""
        if role in {"navigation", "contentinfo", "complementary", "banner"} or any(
            _NON_CONTENT_CLASS.search(str(name)) for name in [*class_names, element_id]
        ):
            element.decompose()

    main_content = soup.select_one("main, article, [role='main']")
    link_root = main_content or soup
    links = [
        urljoin(final_url, anchor["href"])
        for anchor in link_root.find_all("a", href=True)
    ]
    text = (main_content or soup).get_text(separator="\n", strip=True)
    if not text:
        raise ValueError("No readable text could be extracted from the website.")
    return (
        Document(
            page_content=text,
            metadata={
                "source": final_url,
                "source_type": "url",
                "url": final_url,
                "title": title or final_url,
                "document_id": source_document_id("url", final_url),
            },
        ),
        links,
    )


def load_website(url: str) -> Document:
    """Fetch one public HTML page when its robots.txt allows indexing."""
    normalized_url = _validate_public_url(url)
    if not _robots_parser(normalized_url).can_fetch(USER_AGENT, normalized_url):
        raise ValueError(f"Website robots.txt disallows indexing {normalized_url}.")
    document, _ = _page_document(normalized_url)
    return document


def load_website_documents(
    url: str,
    *,
    crawl_same_domain: bool = False,
    max_pages: int | None = None,
) -> list[Document]:
    """Fetch a page and, optionally, a bounded set of robots-allowed same-host links."""
    normalized_url = _validate_public_url(url)
    page_limit = settings.max_crawl_pages if max_pages is None else max_pages
    if page_limit <= 0 or page_limit > settings.max_crawl_pages:
        raise ValueError(
            f"max_pages must be between 1 and {settings.max_crawl_pages}."
        )

    origin_host = urlsplit(normalized_url).hostname
    queue = deque([normalized_url])
    visited: set[str] = set()
    documents: list[Document] = []
    while queue and len(documents) < (page_limit if crawl_same_domain else 1):
        candidate = _validate_public_url(queue.popleft())
        if candidate in visited:
            continue
        visited.add(candidate)
        if urlsplit(candidate).hostname != origin_host:
            continue
        if not _robots_parser(candidate).can_fetch(USER_AGENT, candidate):
            if not documents:
                raise ValueError(f"Website robots.txt disallows indexing {candidate}.")
            continue
        document, links = _page_document(candidate)
        documents.append(document)
        if crawl_same_domain:
            for link in links:
                joined_link = urljoin(candidate, link)
                if urlsplit(joined_link).hostname != origin_host:
                    continue
                try:
                    normalized_link = _validate_public_url(joined_link)
                except ValueError:
                    continue
                if normalized_link not in visited:
                    queue.append(normalized_link)

    return documents
