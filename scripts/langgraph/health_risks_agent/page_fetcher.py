from __future__ import annotations

import time
from typing import Any, Dict, List
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from .page_text import clean_page_text


DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0 Safari/537.36"
    ),
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;"
        "q=0.9,*/*;q=0.8"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


DEFAULT_TIMEOUT_SECONDS = 15
DEFAULT_MAX_CONTENT_BYTES = 300_000


def build_request(url: str) -> Request:
    return Request(url, headers=DEFAULT_HEADERS)


def normalize_url(url: str) -> str:
    if not url:
        return ""

    url = url.strip()

    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"

    return url


def get_domain(url: str) -> str:
    try:
        parsed = urlparse(url)
        return parsed.netloc
    except Exception:
        return ""


def should_retry_fetch(error_message: str) -> bool:
    lowered = str(error_message or "").lower()

    retryable_patterns = [
        "timeout",
        "temporarily unavailable",
        "connection reset",
        "remote end closed connection",
        "timed out",
    ]

    return any(pattern in lowered for pattern in retryable_patterns)


def fetch_page_once(
    source: Dict[str, Any],
    timeout_seconds: int,
    max_content_bytes: int,
) -> Dict[str, Any]:
    normalized_source = dict(source)

    url = normalize_url(normalized_source.get("url", ""))

    result: Dict[str, Any] = {
        "source": normalized_source,
        "url": url,
        "domain": get_domain(url),
        "statusCode": None,
        "contentType": None,
        "finalUrl": url,
        "content": "",
        "rawContent": "",
        "contentLength": 0,
        "fetched": False,
        "error": None,
        "responseTimeMs": None,
    }

    if not url:
        result["error"] = "Missing URL"
        return result

    start_time = time.perf_counter()

    try:
        request = build_request(url)

        with urlopen(request, timeout=timeout_seconds) as response:
            status_code = getattr(response, "status", 200)

            final_url = getattr(response, "url", url)

            headers = response.info()

            content_type = headers.get_content_type()

            raw_bytes = response.read(max_content_bytes)

            try:
                raw_content = raw_bytes.decode("utf-8", errors="ignore")
            except Exception:
                raw_content = str(raw_bytes)

            cleaned_content = clean_page_text(raw_content)

            elapsed_ms = round(
                (time.perf_counter() - start_time) * 1000,
                2,
            )

            result.update({
                "statusCode": status_code,
                "contentType": content_type,
                "finalUrl": final_url,
                "rawContent": raw_content,
                "content": cleaned_content,
                "contentLength": len(cleaned_content),
                "fetched": True,
                "responseTimeMs": elapsed_ms,
            })

            return result

    except HTTPError as exc:
        result["statusCode"] = exc.code
        result["error"] = f"HTTPError: {exc.reason}"

    except URLError as exc:
        result["error"] = f"URLError: {exc.reason}"

    except TimeoutError:
        result["error"] = "TimeoutError"

    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {str(exc)}"

    elapsed_ms = round(
        (time.perf_counter() - start_time) * 1000,
        2,
    )

    result["responseTimeMs"] = elapsed_ms

    return result


def fetch_page(
    source: Dict[str, Any],
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
    max_content_bytes: int = DEFAULT_MAX_CONTENT_BYTES,
    max_retries: int = 1,
) -> Dict[str, Any]:
    """
    Fetch a single source page with lightweight retry support.
    """
    result = fetch_page_once(
        source=source,
        timeout_seconds=timeout_seconds,
        max_content_bytes=max_content_bytes,
    )

    if (
        result.get("fetched")
        or not result.get("error")
        or max_retries <= 0
    ):
        return result

    if not should_retry_fetch(result.get("error")):
        return result

    retry_result = fetch_page_once(
        source=source,
        timeout_seconds=timeout_seconds,
        max_content_bytes=max_content_bytes,
    )

    retry_result["retried"] = True

    return retry_result


def fetch_pages(
    sources: List[Dict[str, Any]],
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
    max_content_bytes: int = DEFAULT_MAX_CONTENT_BYTES,
) -> List[Dict[str, Any]]:
    """
    Fetch multiple source pages sequentially.

    Sequential execution is intentional:
    - easier debugging
    - lower risk of aggressive scraping
    - safer for public healthcare/government websites
    """
    results: List[Dict[str, Any]] = []

    for source in sources:
        fetch_result = fetch_page(
            source=source,
            timeout_seconds=timeout_seconds,
            max_content_bytes=max_content_bytes,
        )

        results.append(fetch_result)

    return results


def filter_successful_fetches(
    fetched_pages: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    return [
        page
        for page in fetched_pages
        if page.get("fetched")
        and page.get("content")
        and not page.get("error")
    ]


def filter_failed_fetches(
    fetched_pages: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    return [
        page
        for page in fetched_pages
        if page.get("error")
    ]


def summarize_fetch_results(
    fetched_pages: List[Dict[str, Any]],
) -> Dict[str, Any]:
    total = len(fetched_pages)

    successful = [
        page
        for page in fetched_pages
        if page.get("fetched") and not page.get("error")
    ]

    failed = filter_failed_fetches(fetched_pages)

    average_response_time = (
        round(
            sum(page.get("responseTimeMs") or 0 for page in successful)
            / len(successful),
            2,
        )
        if successful
        else 0
    )

    content_types = sorted({
        page.get("contentType")
        for page in successful
        if page.get("contentType")
    })

    redirected = len([
        page
        for page in successful
        if page.get("finalUrl") != page.get("url")
    ])

    return {
        "total": total,
        "successful": len(successful),
        "failed": len(failed),
        "redirected": redirected,
        "averageResponseTimeMs": average_response_time,
        "domains": sorted({
            page.get("domain")
            for page in fetched_pages
            if page.get("domain")
        }),
        "contentTypes": content_types,
    }


def fetch_pages_with_summary(
    sources: List[Dict[str, Any]],
) -> Dict[str, Any]:
    fetched_pages = fetch_pages(sources)

    return {
        "pages": fetched_pages,
        "summary": summarize_fetch_results(fetched_pages),
    }