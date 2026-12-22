"""Reusable URL normalization and domain inspection utilities."""

from __future__ import annotations

import posixpath
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

TRACKING_QUERY_PARAMS: frozenset[str] = frozenset(
    {
        "fbclid",
        "gclid",
        "gclsrc",
        "dclid",
        "msclkid",
        "mc_cid",
        "mc_eid",
        "ref",
        "ref_src",
        "ref_url",
        "igshid",
        "yclid",
        "spm",
        "vero_id",
        "_hsenc",
        "_hsmi",
        "mkt_tok",
    }
)

_KNOWN_PUBLISHERS: dict[str, str] = {
    "who.int": "World Health Organization",
    "cdc.gov": "CDC",
    "nih.gov": "NIH",
    "pubmed.ncbi.nlm.nih.gov": "PubMed",
    "nature.com": "Nature",
    "science.org": "Science",
    "thelancet.com": "The Lancet",
    "nejm.org": "NEJM",
    "arxiv.org": "arXiv",
    "ieee.org": "IEEE",
    "reuters.com": "Reuters",
    "apnews.com": "Associated Press",
    "bbc.com": "BBC",
    "bbc.co.uk": "BBC",
    "nytimes.com": "The New York Times",
    "theguardian.com": "The Guardian",
    "washingtonpost.com": "The Washington Post",
    "snopes.com": "Snopes",
    "politifact.com": "PolitiFact",
    "factcheck.org": "FactCheck.org",
    "worldbank.org": "World Bank",
    "un.org": "United Nations",
    "nasa.gov": "NASA",
}

_DUP_WWW_RE = re.compile(r"^(?:www\.)+", re.IGNORECASE)
_DUP_SLASH_RE = re.compile(r"/{2,}")


def _strip_duplicate_www(hostname: str) -> str:
    """Remove one or more leading 'www.' prefixes from a hostname."""
    return _DUP_WWW_RE.sub("", hostname.lower().strip())


def _is_tracking_param(key: str) -> bool:
    """Return True if the query parameter is a known analytics/tracking key."""
    lowered = key.lower()
    return lowered.startswith("utm_") or lowered in TRACKING_QUERY_PARAMS


def _normalize_path(path: str) -> str:
    """Collapse duplicate slashes, resolve dot segments, and trim trailing slash."""
    if not path:
        return ""
    collapsed = _DUP_SLASH_RE.sub("/", path)
    normalized = posixpath.normpath(collapsed)
    if normalized in (".", "/"):
        return ""
    return normalized.rstrip("/")


def normalize_url(url: str, *, upgrade_http_to_https: bool = True) -> str:
    """Normalize a URL into its canonical form for deduplication and comparison.

    Transformations performed:
        - Strip surrounding whitespace.
        - Add ``https://`` when scheme is omitted.
        - Lowercase scheme and host; optionally upgrade ``http`` to ``https``.
        - Strip duplicate leading ``www.`` prefixes.
        - Strip default ports (``:80`` and ``:443``).
        - Remove URL fragments (``#...``).
        - Strip ``utm_*`` and common tracking query parameters, then sort remaining params.
        - Collapse duplicate slashes and remove trailing slash on paths.

    Raises:
        ValueError: If the input is empty or uses a non-HTTP(S) scheme.
    """
    raw = url.strip()
    if not raw:
        raise ValueError("URL must not be empty.")

    if "://" not in raw:
        raw = f"https://{raw.lstrip('/')}"

    parts = urlsplit(raw)
    scheme = parts.scheme.lower()
    if scheme not in {"http", "https"}:
        raise ValueError(f"Unsupported URL scheme: {scheme!r}")

    if upgrade_http_to_https and scheme == "http":
        scheme = "https"

    hostname = parts.hostname
    if not hostname:
        raise ValueError(f"URL is missing a valid hostname: {url!r}")

    host = _strip_duplicate_www(hostname)

    port = parts.port
    default_ports = {"http": 80, "https": 443}
    netloc = host
    if port is not None and port != default_ports.get(scheme):
        netloc = f"{host}:{port}"

    path = _normalize_path(parts.path)

    filtered_params = [
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=False)
        if not _is_tracking_param(k)
    ]
    filtered_params.sort(key=lambda item: (item[0].lower(), item[1]))
    query = urlencode(filtered_params, doseq=True)

    return urlunsplit((scheme, netloc, path, query, ""))


def extract_domain(url: str) -> str:
    """Extract the normalized domain (without leading/duplicate ``www.``)."""
    raw = url.strip()
    if not raw:
        return ""
    if "://" not in raw:
        raw = f"https://{raw.lstrip('/')}"
    hostname = urlsplit(raw).hostname
    if not hostname:
        return ""
    return _strip_duplicate_www(hostname)


def is_https(url: str) -> bool:
    """Return True if the raw URL explicitly uses HTTPS."""
    return url.strip().lower().startswith("https://")


def is_valid_http_url(url: str) -> bool:
    """Return True if the string parses as a valid HTTP or HTTPS URL."""
    try:
        normalize_url(url, upgrade_http_to_https=False)
        return True
    except ValueError:
        return False


def infer_publisher(url: str) -> str:
    """Infer a readable publisher name from a URL's domain."""
    domain = extract_domain(url)
    if not domain:
        return "Unknown"

    if domain in _KNOWN_PUBLISHERS:
        return _KNOWN_PUBLISHERS[domain]

    for known_domain, label in _KNOWN_PUBLISHERS.items():
        if domain.endswith(f".{known_domain}"):
            return label

    primary = domain.split(".")[0]
    if not primary:
        return domain
    return primary.replace("-", " ").replace("_", " ").title()
