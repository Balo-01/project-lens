from __future__ import annotations

from html import unescape
import ipaddress
import re
from datetime import datetime, timezone
from typing import Protocol, Sequence
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

from .country_tools import agent_country_code, country_slug_candidates, dedupe_strings
from .country_reference import GLOBAL_REFERENCE_ZONE_LABEL
from .page_text import prepare_page_text_for_source
from .provider import source_applies_to_country
from .schemas import FuelPriceAgentRequest, TrustedFuelPricePage, TrustedFuelPriceSource

# These sources expose country slug URLs under a shared root URL.
SOURCE_IDS_WITH_COUNTRY_SLUG_URLS = {"src-globalpetrolprices"}

# This pattern finds images in HTML pages.
HTML_IMAGE_SRC_PATTERN = re.compile(
    r'<img[^>]+src=["\']([^"\']+)["\']',
    flags=re.IGNORECASE,
)

# This pattern finds country labels in source chart HTML.
HTML_CHART_LABEL_PATTERN = re.compile(
    r'class="outsideTitle outsideTitleElement"[^>]*>\s*<a href=[^>]*>([^<]+)</a>',
    flags=re.IGNORECASE,
)

# This pattern finds country values in source chart HTML.
HTML_CHART_VALUE_PATTERN = re.compile(
    r'<div style="position: absolute; top: 2px; left: 7px; height: 15px; color: #000000;">'
    r"([0-9]+(?:\.[0-9]+)?)</div>",
    flags=re.IGNORECASE,
)

# This module-level value caches the optional OCR engine.
_RAPIDOCR_ENGINE = None


# Interface used by the agent pipeline to fetch trusted pages.
class TrustedFuelPricePageFetcher(Protocol):
    # Fetch page text for both route locations from selected sources.
    def fetch_pages(
        self,
        request: FuelPriceAgentRequest,
        sources: Sequence[TrustedFuelPriceSource],
    ) -> list[TrustedFuelPricePage]:
        ...


# Runtime page fetcher for trusted fuel price sources.
class RuntimeTrustedFuelPricePageFetcher:
    # Store runtime settings used by this object.
    def __init__(self, timeout_seconds: int = 20, max_download_bytes: int = 2_000_000):
        self._timeout_seconds = timeout_seconds
        self._max_download_bytes = max_download_bytes
        # Keep downloads and OCR work local to one request run.
        self._html_cache: dict[str, str] = {}
        self._binary_cache: dict[str, bytes] = {}
        self._ocr_cache: dict[str, str] = {}
        # Use stable browser-like headers for public pages.
        self._headers = {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0 Safari/537.36"
            ),
        }

    # Fetch page text for both route locations from selected sources.
    def fetch_pages(
        self,
        request: FuelPriceAgentRequest,
        sources: Sequence[TrustedFuelPriceSource],
    ) -> list[TrustedFuelPricePage]:
        pages: list[TrustedFuelPricePage] = []
        # Reset request-local caches before each new route run.
        self._html_cache = {}
        self._binary_cache = {}
        self._ocr_cache = {}

        locations = [
            (
                "departure",
                request.departureLocation.value,
                request.departureLocation.type,
                agent_country_code(request.departureLocation.countryCode),
            ),
            (
                "arrival",
                request.arrivalLocation.value,
                request.arrivalLocation.type,
                agent_country_code(request.arrivalLocation.countryCode),
            ),
        ]

        for source in sources:
            for location_role, location_value, location_type, country_code in locations:
                if not source_applies_to_country(source, country_code):
                    continue

                source_pages = fetch_source_pages(
                    fetcher=self,
                    source=source,
                    location_role=location_role,
                    location_value=location_value,
                    location_type=location_type,
                    country_code=country_code,
                )
                pages.extend(source_pages)

        return pages

    # Download bytes safely and retry a few times before giving up.
    def _download_url_bytes(self, url: str) -> bytes:
        if not is_safe_http_url(url):
            return b""

        for _ in range(3):
            try:
                request = Request(url, headers=self._headers)
                with urlopen(request, timeout=self._timeout_seconds) as response:
                    final_url = response.geturl() if hasattr(response, "geturl") else url
                    if not is_safe_http_url(final_url):
                        continue
                    raw_bytes = read_limited_response(response, self._max_download_bytes)
                if raw_bytes:
                    return raw_bytes
            except Exception:
                continue

        return b""

    # Download HTML safely and reuse it from cache when possible.
    def fetch_page_html(self, url: str) -> str:
        cached = self._html_cache.get(url)
        if cached is not None:
            return cached

        raw_html = self._download_url_bytes(url).decode("utf-8", errors="ignore")

        if raw_html:
            self._html_cache[url] = raw_html

        return raw_html

    # Download binary content safely for OCR image support.
    def fetch_binary_content(self, url: str) -> bytes:
        cached = self._binary_cache.get(url)
        if cached is not None:
            return cached

        raw_bytes = self._download_url_bytes(url)

        if raw_bytes:
            self._binary_cache[url] = raw_bytes

        return raw_bytes


# Fetch useful text from one source for one route location.
def fetch_source_pages(
    *,
    fetcher: RuntimeTrustedFuelPricePageFetcher,
    source: TrustedFuelPriceSource,
    location_role: str,
    location_value: str,
    location_type: str,
    country_code: str,
) -> list[TrustedFuelPricePage]:
    fetch_urls = build_fetch_urls(source, country_code)

    # Try each candidate URL until one yields usable page text.
    for fetch_url in fetch_urls:
        raw_html = fetcher.fetch_page_html(fetch_url)
        if not raw_html:
            continue

        raw_page_text = html_to_text(raw_html)
        if not raw_page_text:
            continue

        raw_page_text = augment_page_text_with_structured_rows(
            fetcher=fetcher,
            fetch_url=fetch_url,
            raw_html=raw_html,
            raw_page_text=raw_page_text,
        )

        page_text = prepare_page_text_for_source(
            source=source,
            fetch_url=fetch_url,
            raw_page_text=raw_page_text,
            location_role=location_role,
            location_value=location_value,
            location_type=location_type,
            country_code=country_code,
        )
        if not page_text:
            continue

        return [
            TrustedFuelPricePage(
                sourceReferenceId=source.sourceReferenceId,
                sourceName=source.sourceName,
                sourceUrl=fetch_url,
                confidenceScore=source.confidenceScore,
                locationRole=location_role,
                lookupLocation={"type": "country", "countryCode": country_code},
                pageText=page_text,
                retrievedAt=datetime.now(timezone.utc).isoformat(),
            )
        ]

    return []


# Build the concrete trusted URLs that should be tried.
def build_fetch_urls(source: TrustedFuelPriceSource, country_code: str) -> list[str]:
    normalized_country_code = agent_country_code(country_code)
    if source.sourceReferenceId in SOURCE_IDS_WITH_COUNTRY_SLUG_URLS:
        source_root = root_url(source.sourceUrl)
        urls: list[str] = []
        for country_slug in country_slug_candidates(normalized_country_code):
            urls.append(urljoin(source_root, f"{country_slug}/kerosene_prices/"))

        urls.extend([source.sourceUrl, urljoin(source_root, "kerosene_prices/"), source_root])
        return dedupe_strings(urls)

    return [source.sourceUrl]


# Return the root URL so country-specific paths stay valid.
def root_url(source_url: str) -> str:
    parsed = urlsplit(source_url)
    if not parsed.scheme or not parsed.netloc:
        return source_url

    return f"{parsed.scheme}://{parsed.netloc}/"


# Add structured rows found in HTML charts or OCR images.
def augment_page_text_with_structured_rows(
    *,
    fetcher: RuntimeTrustedFuelPricePageFetcher,
    fetch_url: str,
    raw_html: str,
    raw_page_text: str,
) -> str:
    extra_sections: list[str] = []

    chart_rows = extract_chart_price_rows_from_html(raw_html)
    if chart_rows:
        extra_sections.append("Structured price chart rows:\n" + chart_rows)

    regional_table_text = extract_structured_price_table_text(
        fetcher,
        fetch_url,
        raw_html=raw_html,
    )
    if regional_table_text:
        extra_sections.append("Regional reference price table OCR:\n" + regional_table_text)

    if not extra_sections:
        return raw_page_text

    return raw_page_text + "\n\n" + "\n\n".join(extra_sections)


# Find relevant images and extract table text with OCR.
def extract_structured_price_table_text(
    fetcher: RuntimeTrustedFuelPricePageFetcher,
    fetch_url: str,
    *,
    raw_html: str | None = None,
) -> str:
    cached = fetcher._ocr_cache.get(fetch_url)
    if cached is not None:
        return cached

    raw_html = raw_html or fetcher.fetch_page_html(fetch_url)
    if not raw_html:
        fetcher._ocr_cache[fetch_url] = ""
        return ""

    image_urls = extract_structured_price_table_image_urls(raw_html, fetch_url)
    if not image_urls:
        fetcher._ocr_cache[fetch_url] = ""
        return ""

    for image_url in image_urls:
        image_bytes = fetcher.fetch_binary_content(image_url)
        if not image_bytes:
            continue

        regional_table_text = ocr_structured_price_table_text(image_bytes)
        if regional_table_text:
            fetcher._ocr_cache[fetch_url] = regional_table_text
            return regional_table_text

    fetcher._ocr_cache[fetch_url] = ""
    return ""


# Read an HTTP response with a strict size limit.
def read_limited_response(response, max_download_bytes: int) -> bytes:
    if max_download_bytes <= 0:
        return b""

    raw_bytes = response.read(max_download_bytes + 1)
    if len(raw_bytes) > max_download_bytes:
        return b""
    return raw_bytes


# Allow only safe HTTP or HTTPS URLs for runtime fetches.
def is_safe_http_url(url: str) -> bool:
    parsed_url = urlsplit(url or "")
    if parsed_url.scheme not in {"http", "https"}:
        return False
    if not parsed_url.netloc or not parsed_url.hostname:
        return False

    hostname = parsed_url.hostname.strip().lower().rstrip(".")
    if hostname == "localhost" or hostname.endswith((".localhost", ".local")):
        return False

    try:
        ip_address = ipaddress.ip_address(hostname.strip("[]"))
    except ValueError:
        return True

    return not (
        ip_address.is_private
        or ip_address.is_loopback
        or ip_address.is_link_local
        or ip_address.is_multicast
        or ip_address.is_reserved
        or ip_address.is_unspecified
    )


# Convert HTML into plain text for parsing.
def html_to_text(raw_html: str) -> str:
    text = re.sub(r"<script.*?</script>", " ", raw_html, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<style.*?</style>", " ", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<[^>]+>", " ", text)
    text = unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:30000]


# Rebuild country price rows from HTML chart labels and values.
def extract_chart_price_rows_from_html(raw_html: str) -> str:
    labels = [normalize_chart_label(label) for label in HTML_CHART_LABEL_PATTERN.findall(raw_html or "")]
    values = HTML_CHART_VALUE_PATTERN.findall(raw_html or "")
    if not labels or not values:
        return ""

    if len(labels) != len(values):
        pair_count = min(len(labels), len(values))
        if pair_count == 0:
            return ""
        labels = labels[:pair_count]
        values = values[:pair_count]

    lines = [
        f"{label} | {value} USD/Liter"
        for label, value in zip(labels, values)
        if label and value
    ]
    return "\n".join(dedupe_strings(lines))


# Clean one chart label before matching it to a country.
def normalize_chart_label(raw_label: str) -> str:
    label = unescape(raw_label or "").replace("\xa0", " ")
    return re.sub(r"\s+", " ", label).strip()


# Collect image URLs that look like fuel price tables.
def extract_structured_price_table_image_urls(raw_html: str, fetch_url: str) -> list[str]:
    keyword_hints = ("fuel", "price", "analysis", "monitor", "jet", "kerosene")
    candidate_urls: list[str] = []

    for raw_image_url in HTML_IMAGE_SRC_PATTERN.findall(raw_html or ""):
        normalized_url = urljoin(fetch_url, unescape(raw_image_url))
        if not is_safe_http_url(normalized_url):
            continue

        lowered_url = normalized_url.lower()
        if not lowered_url.endswith((".jpg", ".jpeg", ".png", ".webp")):
            continue

        match_score = sum(keyword in lowered_url for keyword in keyword_hints)
        if match_score >= 2:
            candidate_urls.append(normalized_url)

    return dedupe_strings(candidate_urls)


# Turn a reference-price image into normalized text rows.
def ocr_structured_price_table_text(image_bytes: bytes) -> str:
    ocr_engine = get_rapidocr_engine()
    if ocr_engine is None:
        return ""

    try:
        result, _ = ocr_engine(image_bytes)
    except Exception:
        return ""

    if not result:
        return ""

    token_text = " ".join(str(item[1]).strip() for item in result if len(item) >= 2)
    row_pattern = re.compile(
        r"(Jetfuelprice|Global/?Jetfuelprice|Asia\s*&?\s*Oceania|Europe\s*&?\s*CIS|Middle\s*East|North\s*America|Latin\s*America\s*&?\s*Caribbean|Africa\*?)\s+"
        r"(\d+%)\s+"
        r"([0-9][0-9,]*(?:\.[0-9]+)?)\s+"
        r"([0-9][0-9,]*(?:\.[0-9]+)?)\s+"
        r"([0-9][0-9,]*(?:\.[0-9]+)?)\s+"
        r"([0-9][0-9,]*(?:\.[0-9]+)?)",
        flags=re.IGNORECASE,
    )

    lines: list[str] = []
    for match in row_pattern.finditer(token_text):
        zone_label = normalize_structured_zone_label(match.group(1))
        if not zone_label:
            continue

        lines.append(
            (
                f"{zone_label} | {match.group(2)} | {match.group(3)} cts/gal | "
                f"{match.group(4)} $/bbl | {match.group(5)} $/t | {match.group(6)} index value"
            )
        )

    return "\n".join(dedupe_strings(lines))


# Load RapidOCR only when OCR is actually needed.
def get_rapidocr_engine():
    global _RAPIDOCR_ENGINE

    if _RAPIDOCR_ENGINE is not None:
        return _RAPIDOCR_ENGINE

    try:
        from rapidocr_onnxruntime import RapidOCR  # type: ignore[import-not-found]
    except ImportError:
        return None

    _RAPIDOCR_ENGINE = RapidOCR()
    return _RAPIDOCR_ENGINE


# Normalize OCR zone labels to the labels used by reference-price rows.
def normalize_structured_zone_label(raw_label: str) -> str:
    normalized_value = re.sub(r"[^a-z]+", "", (raw_label or "").lower())
    zone_map = {
        "africa": "Africa",
        "asiaoceania": "Asia & Oceania",
        "europecis": "Europe & CIS",
        "globaljetfuelprice": GLOBAL_REFERENCE_ZONE_LABEL,
        "jetfuelprice": GLOBAL_REFERENCE_ZONE_LABEL,
        "latinamericacaribbean": "Latin America & Caribbean",
        "middleeast": "Middle East",
        "northamerica": "North America",
    }
    return zone_map.get(normalized_value, "")
