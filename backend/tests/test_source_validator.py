"""Unit tests for SourceValidator (deterministic, zero network calls)."""

from __future__ import annotations

import pytest

from app.schemas.evidence import CredibilityTier, SourceCategory
from app.services.source_validator import SourceValidator


@pytest.fixture
def validator() -> SourceValidator:
    return SourceValidator()


@pytest.mark.parametrize(
    ("url", "expected_category", "expected_tier", "expected_reputation"),
    [
        ("https://www.cdc.gov/flu/about/index.html", SourceCategory.GOVERNMENT, CredibilityTier.TIER_1, "high"),
        ("https://www.nature.com/articles/s41586-024-00001", SourceCategory.PEER_REVIEWED, CredibilityTier.TIER_1, "high"),
        ("https://arxiv.org/abs/2401.12345", SourceCategory.ACADEMIC, CredibilityTier.TIER_1, "high"),
        ("https://mit.edu/research/report", SourceCategory.UNIVERSITY, CredibilityTier.TIER_1, "high"),
        ("https://www.who.int/news-room/fact-sheets", SourceCategory.ORGANIZATION, CredibilityTier.TIER_1, "high"),
        ("https://www.reuters.com/world/article-123", SourceCategory.NEWS, CredibilityTier.TIER_2, "high"),
        ("https://medium.com/@someone/my-theory", SourceCategory.PERSONAL_BLOG, CredibilityTier.TIER_4, "low"),
        ("http://random-unverified-site.xyz/post", SourceCategory.UNKNOWN, CredibilityTier.TIER_3, "unknown"),
    ],
)
def test_validate_classifies_sources_accurately(
    validator: SourceValidator,
    url: str,
    expected_category: SourceCategory,
    expected_tier: CredibilityTier,
    expected_reputation: str,
) -> None:
    meta = validator.validate(url)
    assert meta.category == expected_category
    assert meta.credibility_tier == expected_tier
    assert meta.reputation_level == expected_reputation
    assert meta.is_https is url.startswith("https://")
    assert meta.explanation


def test_validate_handles_missing_domain_safely(validator: SourceValidator) -> None:
    meta = validator.validate("")
    assert meta.category == SourceCategory.UNKNOWN
    assert meta.credibility_tier == CredibilityTier.TIER_4
    assert meta.domain == "unknown"


def test_validate_generic_org_domain(validator: SourceValidator) -> None:
    meta = validator.validate("https://example-foundation.org/about")
    assert meta.category == SourceCategory.ORGANIZATION
    assert meta.credibility_tier == CredibilityTier.TIER_3
    assert meta.reputation_level == "moderate"
