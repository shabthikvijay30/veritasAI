"""Pydantic schemas for agent inputs, outputs, analyst audits, and judge verdicts."""

from __future__ import annotations

from enum import Enum
from typing import Generic, TypeVar

from pydantic import BaseModel, Field

from app.schemas.ai import LLMUsage
from app.schemas.debate import AgentRole, DebateArgument, EvidenceReference
from app.schemas.evidence import EvidenceItem, EvidenceStance

T = TypeVar("T")


class VerdictType(str, Enum):
    """Allowed final verdict categories produced by the Judge agent."""

    SUPPORTED = "SUPPORTED"
    REFUTED = "REFUTED"
    MIXED = "MIXED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class ConfidenceLevel(str, Enum):
    """Human-readable confidence bucket for agent outputs and verdicts."""

    HIGH = "HIGH"
    MODERATE = "MODERATE"
    LOW = "LOW"
    VERY_LOW = "VERY_LOW"


class IssueSeverity(str, Enum):
    """Severity rating for issues flagged by the Critical Analyst."""

    HIGH = "HIGH"
    MODERATE = "MODERATE"
    LOW = "LOW"


class ResearchOutput(BaseModel):
    """Structured output returned by PRO and CON Researcher agents."""

    agent_role: AgentRole
    stance: EvidenceStance
    supporting_arguments: list[DebateArgument] = Field(default_factory=list)
    opposing_arguments: list[DebateArgument] = Field(default_factory=list)
    referenced_evidence: list[EvidenceItem] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    findings_summary: str = Field(..., description="Summary of research findings.")
    limitations: list[str] = Field(default_factory=list)
    confidence: float = Field(..., ge=0.0, le=1.0)
    confidence_level: ConfidenceLevel
    insufficient_evidence: bool = Field(default=False)
    queries_used: list[str] = Field(default_factory=list)
    duplicate_count: int = Field(default=0, ge=0)


class AnalystIssue(BaseModel):
    """Structured audit issue identified by the Critical Analyst."""

    issue_type: str = Field(
        ...,
        examples=["logical_fallacy", "unsupported_conclusion", "citation_mismatch"],
    )
    severity: IssueSeverity = Field(default=IssueSeverity.MODERATE)
    description: str
    related_evidence_ids: list[str] = Field(default_factory=list)
    related_argument_ids: list[str] = Field(default_factory=list)


class SourceAuditItem(BaseModel):
    """Per-source quality note produced during Critical Analyst review."""

    evidence_id: str
    domain: str
    credibility_score: int = Field(..., ge=0, le=100)
    is_duplicate: bool = Field(default=False)
    is_outdated: bool = Field(default=False)
    quality_assessment: str
    notes: str | None = None


class AnalystReport(BaseModel):
    """Structured audit report produced by the Critical Analyst agent."""

    overall_assessment: str
    source_quality_summary: str
    source_audits: list[SourceAuditItem] = Field(default_factory=list)
    duplicate_evidence_ids: list[str] = Field(default_factory=list)
    duplicate_domains: dict[str, list[str]] = Field(default_factory=dict)
    outdated_evidence_ids: list[str] = Field(default_factory=list)
    weak_evidence_ids: list[str] = Field(default_factory=list)
    logical_fallacies: list[AnalystIssue] = Field(default_factory=list)
    unsupported_conclusions: list[AnalystIssue] = Field(default_factory=list)
    citation_mismatches: list[AnalystIssue] = Field(default_factory=list)
    uncertainty_notes: list[str] = Field(default_factory=list)
    asymmetry_assessment: str = Field(
        ...,
        description="Assessment of whether evidence strength differs significantly across sides.",
    )
    needs_followup_research: bool = Field(default=False)
    followup_queries: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class JudgeVerdict(BaseModel):
    """Final structured verdict produced by the Judge agent."""

    verdict: VerdictType
    summary: str
    reasoning: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    confidence_level: ConfidenceLevel
    limitations: list[str] = Field(default_factory=list)
    evidence_references: list[EvidenceReference] = Field(default_factory=list)
    supporting_evidence_ids: list[str] = Field(default_factory=list)
    opposing_evidence_ids: list[str] = Field(default_factory=list)
    decisive_factors: list[str] = Field(default_factory=list)
    override_applied: bool = Field(default=False)
    override_reason: str | None = None


class AgentResponse(BaseModel, Generic[T]):
    """Uniform wrapper separating retrieved evidence from AI-generated analysis."""

    agent_role: AgentRole
    success: bool
    data: T | None = None
    error: str | None = None
    model: str | None = None
    usage: LLMUsage | None = None
    duration_ms: float | None = Field(default=None, ge=0)
    warnings: list[str] = Field(default_factory=list)
    retrieved_evidence: list[EvidenceItem] = Field(
        default_factory=list,
        description="Verified retrieved evidence items (distinct from AI analysis in `data`).",
    )
