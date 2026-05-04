from __future__ import annotations

from contextlib import contextmanager
from html import unescape
import ipaddress
import os
import re
from datetime import datetime, timezone
from typing import Any, Iterator, Protocol, Sequence
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

from .country_tools import agent_country_code, country_name_candidates, country_slug_candidates, dedupe_strings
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
_RAPIDOCR_INIT_ATTEMPTED = False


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
        if source.sourceReferenceId in SOURCE_IDS_WITH_COUNTRY_SLUG_URLS and not source_page_text_has_country_price_signal(
            page_text=page_text,
            country_code=country_code,
        ):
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


# Ensure country-slug pages contain country and positive price evidence before accepting them.
def source_page_text_has_country_price_signal(*, page_text: str, country_code: str) -> bool:
    normalized_text = str(page_text or "")
    lowered_text = normalized_text.lower()

    has_country_name = any(
        country_name.lower() in lowered_text
        for country_name in country_name_candidates(country_code)
    )
    if not has_country_name:
        return False

    # Reject pages that expose an explicit country "current price" equal to zero.
    explicit_current_price_match = re.search(
        rf"Current\s+price\s*({NUMBER_VALUE_PATTERN})\s*Measure\s*(?:USD|U\.S\.\s*Dollar)\s*/\s*Liter",
        normalized_text,
        flags=re.IGNORECASE,
    )
    if explicit_current_price_match is not None:
        numeric_value = parse_price_token_value(explicit_current_price_match.group(1))
        return numeric_value is not None and numeric_value > 0

    explicit_sentence_price_match = re.search(
        rf"(?:is|equals)\s*({NUMBER_VALUE_PATTERN})\s*per\s*liter",
        normalized_text,
        flags=re.IGNORECASE,
    )
    if explicit_sentence_price_match is not None:
        numeric_value = parse_price_token_value(explicit_sentence_price_match.group(1))
        return numeric_value is not None and numeric_value > 0

    for match in re.finditer(r"[0-9][0-9,]*(?:\.[0-9]+)?", normalized_text):
        numeric_value = parse_price_token_value(match.group(0))
        if numeric_value is None:
            continue
        if numeric_value > 0:
            return True

    return False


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


# Numeric token used by page-signal and OCR normalization helpers.
NUMBER_VALUE_PATTERN = r"[0-9][0-9,]*(?:\.[0-9]+)?"


# Parse one numeric token into a float when possible.
def parse_price_token_value(value: str) -> float | None:
    normalized_value = normalize_ocr_numeric_value_text(value)
    if not normalized_value:
        return None

    try:
        return float(normalized_value)
    except ValueError:
        return None


# Normalize OCR numeric text so values like "1.476.88" become "1476.88".
def normalize_ocr_numeric_value_text(value: str) -> str:
    raw_value = re.sub(r"[^0-9,.\-]+", "", str(value or ""))
    if not raw_value:
        return ""

    if raw_value.count(".") > 1:
        dot_parts = [part for part in raw_value.split(".") if part]
        if len(dot_parts) >= 2:
            raw_value = "".join(dot_parts[:-1]) + "." + dot_parts[-1]

    if raw_value.count(",") > 1 and "." not in raw_value:
        comma_parts = [part for part in raw_value.split(",") if part]
        if len(comma_parts) >= 2:
            raw_value = "".join(comma_parts[:-1]) + "." + comma_parts[-1]

    if "," in raw_value and "." in raw_value:
        raw_value = raw_value.replace(",", "")

    return raw_value


# Extract stable OCR token text and top-left position when available.
def extract_ocr_token(item: Any) -> tuple[str, float | None, float | None]:
    if not isinstance(item, (list, tuple)) or len(item) < 2:
        return "", None, None

    token_text = str(item[1] or "").strip()
    if not token_text:
        return "", None, None

    token_box = item[0]
    if not isinstance(token_box, (list, tuple)):
        return token_text, None, None

    try:
        points = [
            point
            for point in token_box
            if isinstance(point, (list, tuple)) and len(point) >= 2
        ]
        if not points:
            return token_text, None, None

        x_value = min(float(point[0]) for point in points)
        y_value = min(float(point[1]) for point in points)
        return token_text, x_value, y_value
    except Exception:
        return token_text, None, None


# Pick the best token value for one OCR row and one X coordinate range.
def select_row_token_value(
    row_tokens: list[tuple[str, float]],
    *,
    min_x: float,
    max_x: float,
    require_percent: bool,
) -> str | None:
    candidates: list[tuple[float, str]] = []
    for token_text, token_x in row_tokens:
        if token_x < min_x or token_x > max_x:
            continue

        contains_percent = "%" in token_text
        if require_percent and not contains_percent:
            continue
        if not require_percent and contains_percent:
            continue

        numeric_value = parse_price_token_value(token_text)
        if numeric_value is None:
            continue
        if numeric_value <= 0:
            continue

        normalized_numeric_text = normalize_ocr_numeric_value_text(token_text)
        if not normalized_numeric_text:
            continue

        candidates.append((token_x, normalized_numeric_text))

    if not candidates:
        return None

    candidates.sort(key=lambda candidate: candidate[0])
    return candidates[0][1]


# Build normalized reference-price rows from OCR tokens that contain coordinates.
def build_structured_rows_from_ocr_tokens(result: list[Any]) -> list[str]:
    parsed_tokens = [extract_ocr_token(item) for item in result]
    coordinate_tokens = [
        (token_text, token_x, token_y)
        for token_text, token_x, token_y in parsed_tokens
        if token_text and token_x is not None and token_y is not None
    ]
    if not coordinate_tokens:
        return []

    zone_rows: list[tuple[str, float]] = []
    for token_text, _, token_y in coordinate_tokens:
        zone_label = normalize_structured_zone_label(token_text)
        if not zone_label:
            continue
        zone_rows.append((zone_label, float(token_y)))

    if not zone_rows:
        return []

    lines: list[str] = []
    for zone_label, zone_y in zone_rows:
        row_tokens = [
            (token_text, float(token_x))
            for token_text, token_x, token_y in coordinate_tokens
            if abs(float(token_y) - zone_y) <= 8
        ]

        share_value = select_row_token_value(row_tokens, min_x=320, max_x=520, require_percent=True)
        cts_per_gallon_value = select_row_token_value(row_tokens, min_x=520, max_x=700, require_percent=False)
        per_barrel_value = select_row_token_value(row_tokens, min_x=700, max_x=870, require_percent=False)
        per_tonne_value = select_row_token_value(row_tokens, min_x=870, max_x=1060, require_percent=False)
        index_value = select_row_token_value(row_tokens, min_x=1060, max_x=1280, require_percent=False)

        row_parts = [zone_label]
        if share_value:
            row_parts.append(f"{share_value}%")
        if cts_per_gallon_value:
            row_parts.append(f"{cts_per_gallon_value} cts/gal")
        if per_barrel_value:
            row_parts.append(f"{per_barrel_value} $/bbl")
        if per_tonne_value:
            row_parts.append(f"{per_tonne_value} $/t")
        if index_value:
            row_parts.append(f"{index_value} index value")

        # Keep only rows that include at least one extractable measurement.
        has_measurement = any(
            "cts/gal" in row_part or "$/bbl" in row_part or "$/t" in row_part
            for row_part in row_parts
        )
        if not has_measurement:
            continue

        lines.append(" | ".join(row_parts))

    return dedupe_strings(lines)


# Fallback regex parser for OCR outputs that do not expose coordinates.
def build_structured_rows_from_flat_ocr_text(token_text: str) -> list[str]:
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

    return dedupe_strings(lines)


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

    coordinate_lines = build_structured_rows_from_ocr_tokens(result)
    if coordinate_lines:
        return "\n".join(coordinate_lines)

    token_text = " ".join(str(item[1]).strip() for item in result if len(item) >= 2)
    fallback_lines = build_structured_rows_from_flat_ocr_text(token_text)

    return "\n".join(fallback_lines)


# Temporarily silence native stderr writes (used by ONNX runtime import on some hosts).
@contextmanager
def suppress_native_stderr() -> Iterator[None]:
    original_stderr_fd: int | None = None
    null_stderr_fd: int | None = None
    try:
        try:
            original_stderr_fd = os.dup(2)
            null_stderr_fd = os.open(os.devnull, os.O_WRONLY)
            os.dup2(null_stderr_fd, 2)
        except OSError:
            original_stderr_fd = None
            null_stderr_fd = None
        yield
    finally:
        if original_stderr_fd is not None:
            try:
                os.dup2(original_stderr_fd, 2)
            except OSError:
                pass
            try:
                os.close(original_stderr_fd)
            except OSError:
                pass
        if null_stderr_fd is not None:
            try:
                os.close(null_stderr_fd)
            except OSError:
                pass


# Prepare ONNX runtime logging/runtime bridge before OCR engine creation.
def warm_up_onnxruntime_runtime() -> None:
    try:
        with suppress_native_stderr():
            import onnxruntime as ort  # type: ignore[import-not-found]
    except Exception:
        return

    try:
        # Hide warning-level runtime bridge noise; keep only real errors.
        ort.set_default_logger_severity(3)
    except Exception:
        pass

    try:
        preload_dlls = getattr(ort, "preload_dlls", None)
        if callable(preload_dlls):
            preload_dlls(cuda=False, cudnn=False, msvc=True)
    except Exception:
        pass


# Load RapidOCR only when OCR is actually needed.
def get_rapidocr_engine():
    global _RAPIDOCR_ENGINE, _RAPIDOCR_INIT_ATTEMPTED

    if _RAPIDOCR_ENGINE is not None:
        return _RAPIDOCR_ENGINE
    if _RAPIDOCR_INIT_ATTEMPTED:
        return None

    _RAPIDOCR_INIT_ATTEMPTED = True
    warm_up_onnxruntime_runtime()

    try:
        with suppress_native_stderr():
            from rapidocr_onnxruntime import RapidOCR  # type: ignore[import-not-found]
    except ImportError:
        return None

    try:
        with suppress_native_stderr():
            _RAPIDOCR_ENGINE = RapidOCR()
    except Exception:
        _RAPIDOCR_ENGINE = None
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
