"""Unit tests for URL utilities and EvidenceProcessor."""

from __future__ import annotations

import pytest

from app.schemas.evidence import EvidenceStance, SourceCategory
from app.schemas.search import SearchResponse, SearchResult
from app.services.evidence_processor import EvidenceProcessor
from app.utils.url_utils import extract_domain, is_valid_http_url, normalize_url


@pytest.mark.parametrize(
    ("raw_url", "expected"),
    [
        (
            "http://www.www.Example.com/news/article/?utm_source=twitter&utm_medium=social&id=42#top",
            "https://example.com/news/article?id=42",
        ),
        (
            "https://reuters.com/world//europe/?fbclid=abc123&b=2&a=1#section",
            "https://reuters.com/world/europe?a=1&b=2",
        ),
        (
            "example.org/path/",
            "https://example.org/path",
        ),
        (
            "https://www.cdc.gov:443/",
            "https://cdc.gov",
        ),
    ],
)
def test_normalize_url(raw_url: str, expected: str) -> None:
    assert normalize_url(raw_url) == expected


def test_normalize_url_rejects_invalid_scheme() -> None:
    with pytest.raises(ValueError):
        normalize_url("ftp://example.com/file.txt")
    assert is_valid_http_url("https://example.com") is True
    assert is_valid_http_url("javascript:alert(1)") is False
    assert extract_domain("https://www.www.who.int/health") == "who.int"


def test_evidence_processor_generates_ids_and_deduplicates() -> None:
    response = SearchResponse(
        query="coffee heart health study",
        retrieved_at="2026-12-22T04:00:00+00:00",
        results=[
            SearchResult(
                title="Coffee and Cardiovascular Health",
                url="https://www.nature.com/articles/coffee-1?utm_source=rss",
                content="Peer-reviewed observational study examining moderate coffee intake and outcomes.",
                published_date="2026-05-10",
                query="coffee heart health study",
            ),
            SearchResult(
                title="Coffee and Cardiovascular Health",
                url="http://www.www.nature.com/articles/coffee-1/#summary",
                content="Duplicate listing with tracking fragment and http scheme.",
                published_date="2026-05-10",
                query="coffee heart health study",
            ),
            SearchResult(
                title="Syndicated Health Report on Coffee",
                url="https://www.reuters.com/business/healthcare/coffee-study-2026/",
                content="Reuters summary covering the multi-year cohort study findings on cardiovascular markers.",
                published_date="2026-06-01",
                query="coffee heart health study",
            ),
            SearchResult(
                title="Syndicated Health Report on Coffee",
                url="https://mirror-news.example.com/coffee-copy",
                content="Reuters summary covering the multi-year cohort study findings on cardiovascular markers.",
                published_date="2026-06-01",
                query="coffee heart health study",
            ),
        ],
    )

    processor = EvidenceProcessor()
    batch = processor.process_response(
        response,
        stance=EvidenceStance.SUPPORTING,
        include_duplicates=False,
    )

    assert batch.total_raw == 4
    assert batch.total_unique == 2
    assert batch.duplicate_count == 2

    ids = [item.evidence_id for item in batch.items]
    assert ids == ["EVID-001", "EVID-002"]

    first, second = batch.items
    assert first.canonical_url == "https://nature.com/articles/coffee-1"
    assert first.source_type == SourceCategory.PEER_REVIEWED
    assert first.stance == EvidenceStance.SUPPORTING
    assert first.retrieved_date == "2026-12-22T04:00:00+00:00"
    assert second.source_type == SourceCategory.NEWS

    assert batch.canonical_url_map == {
        "https://nature.com/articles/coffee-1": "EVID-001",
        "https://reuters.com/business/healthcare/coffee-study-2026": "EVID-002",
    }
    assert batch.duplicates[0].duplicate_of == "EVID-001"
    assert batch.duplicates[0].evidence_id == "EVID-001-DUP1"
    assert batch.duplicates[1].duplicate_of == "EVID-002"
    assert batch.duplicates[1].evidence_id == "EVID-002-DUP1"
