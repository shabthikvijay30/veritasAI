"""Pydantic schemas for evidence items, source validation, and credibility scoring."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class EvidenceStance(str, Enum):
    """Optional stance classification attached to an evidence item."""

    SUPPORTING = "SUPPORTING"
    OPPOSING = "OPPOSING"
    NEUTRAL = "NEUTRAL"
    UNKNOWN = "UNKNOWN"


class SourceCategory(str, Enum):
    """Deterministic source category assigned by SourceValidator."""

    GOVERNMENT = "Government"
    ACADEMIC = "Academic"
    UNIVERSITY = "University"
    PEER_REVIEWED = "Peer-reviewed"
    NEWS = "News"
    ORGANIZATION = "Organization"
    PERSONAL_BLOG = "Personal Blog"
    UNKNOWN = "Unknown"


class CredibilityTier(str, Enum):
    """Coarse credibility tier for source classification."""

    TIER_1 = "TIER_1"
    TIER_2 = "TIER_2"
    TIER_3 = "TIER_3"
    TIER_4 = "TIER_4"


class CredibilityLevel(str, Enum):
    """Human-readable confidence/credibility bucket."""

    HIGH = "HIGH"
    MODERATE = "MODERATE"
    LOW = "LOW"
    VERY_LOW = "VERY_LOW"


class SourceMetadata(BaseModel):
    """Deterministic source classification output from SourceValidator."""

    domain: str
    publisher: str
    category: SourceCategory
    credibility_tier: CredibilityTier
    is_https: bool
    reputation_level: str = Field(..., description="One of: high, moderate, unknown, low.")
    matched_rule: str = Field(..., description="Rule name that determined classification.")
    explanation: str


class CredibilityAssessment(BaseModel):
    """Deterministic credibility score output from CredibilityService."""

    score: int = Field(..., ge=0, le=100)
    confidence_level: CredibilityLevel
    explanation: str
    breakdown: dict[str, int | float] = Field(default_factory=dict)


class EvidenceItem(BaseModel):
    """Structured evidence record produced by EvidenceProcessor (non-DB schema)."""

    evidence_id: str = Field(..., examples=["EVID-001"])
    title: str
    url: str
    canonical_url: str
    publisher: str
    publication_date: str | None = None
    retrieved_date: str
    snippet: str
    source_type: SourceCategory
    credibility_level: CredibilityLevel
    credibility_score: int = Field(..., ge=0, le=100)
    query: str
    stance: EvidenceStance = Field(default=EvidenceStance.UNKNOWN)
    is_duplicate: bool = Field(default=False)
    duplicate_of: str | None = Field(default=None)
    source_metadata: SourceMetadata | None = Field(default=None)
    credibility_explanation: str | None = Field(default=None)


class ProcessedEvidenceBatch(BaseModel):
    """Aggregated output returned by EvidenceProcessor."""

    items: list[EvidenceItem] = Field(default_factory=list)
    duplicates: list[EvidenceItem] = Field(default_factory=list)
    canonical_url_map: dict[str, str] = Field(default_factory=dict)
    duplicate_count: int = Field(default=0, ge=0)
    total_raw: int = Field(default=0, ge=0)
    total_unique: int = Field(default=0, ge=0)
