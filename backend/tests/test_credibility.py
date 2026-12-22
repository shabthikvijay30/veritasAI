"""Unit tests for CredibilityService (deterministic scoring, zero AI)."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.schemas.evidence import CredibilityLevel, SourceCategory
from app.services.credibility_service import CredibilityService

REF_NOW = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def service() -> CredibilityService:
    return CredibilityService()


def test_high_credibility_recent_peer_reviewed_source(service: CredibilityService) -> None:
    assessment = service.score(
        source_category=SourceCategory.PEER_REVIEWED,
        publication_date="2026-10-01",
        is_https=True,
        domain_reputation="high",
        duplicate_count=0,
        reference_time=REF_NOW,
    )
    assert assessment.score == 100
    assert assessment.confidence_level == CredibilityLevel.HIGH
    assert assessment.breakdown["category_base"] == 70
    assert assessment.breakdown["publication_date"] == 10
    assert "Peer-reviewed" in assessment.explanation


def test_low_credibility_old_http_personal_blog(service: CredibilityService) -> None:
    assessment = service.score(
        source_category=SourceCategory.PERSONAL_BLOG,
        publication_date="2015-03-10",
        is_https=False,
        domain_reputation="low",
        duplicate_count=4,
        reference_time=REF_NOW,
    )
    assert assessment.score < 35
    assert assessment.confidence_level == CredibilityLevel.VERY_LOW
    assert assessment.breakdown["https"] == -8
    assert assessment.breakdown["duplicates"] == -3


def test_missing_publication_date_reduces_score(service: CredibilityService) -> None:
    with_date = service.score(
        source_category=SourceCategory.NEWS,
        publication_date="2026-11-15",
        is_https=True,
        domain_reputation="high",
        reference_time=REF_NOW,
    )
    without_date = service.score(
        source_category=SourceCategory.NEWS,
        publication_date=None,
        is_https=True,
        domain_reputation="high",
        reference_time=REF_NOW,
    )
    assert without_date.score < with_date.score
    assert without_date.breakdown["publication_date"] == -2


def test_duplicates_do_not_inflate_score(service: CredibilityService) -> None:
    clean = service.score(
        source_category=SourceCategory.GOVERNMENT,
        publication_date="2026-08-01",
        is_https=True,
        domain_reputation="high",
        duplicate_count=0,
        reference_time=REF_NOW,
    )
    duped = service.score(
        source_category=SourceCategory.GOVERNMENT,
        publication_date="2026-08-01",
        is_https=True,
        domain_reputation="high",
        duplicate_count=2,
        reference_time=REF_NOW,
    )
    assert duped.score <= clean.score
    assert duped.breakdown["duplicates"] == 0
