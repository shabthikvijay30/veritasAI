"""Pydantic DTOs for persisted investigations, evidence records, and agent logs."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.graph.state import NodeErrorRecord, WorkflowMetadata
from app.schemas.agent import AnalystReport, JudgeVerdict, ResearchOutput
from app.schemas.category import ClaimCategory


class EvidenceRecordDTO(BaseModel):
    """API representation of a persisted evidence row."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    investigation_id: str
    evidence_id: str
    stance: str
    title: str
    url: str
    canonical_url: str | None = None
    publisher: str
    publication_date: str | None = None
    retrieved_date: str
    source_type: str | None = None
    credibility_level: str | None = None
    credibility_score: int
    summary: str
    is_duplicate: bool = False
    duplicate_of: str | None = None


class AgentLogDTO(BaseModel):
    """API representation of a persisted agent/node lifecycle log row."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    investigation_id: str
    agent_name: str
    status: str
    message: str
    timestamp: str
    duration_ms: float | None = None
    attempt: int = 1
    detail: str | None = None


class InvestigationReportPayload(BaseModel):
    """Structured serialized report persisted in ``investigations.report_json``."""

    classification: ClaimCategory | None = None
    support_research: ResearchOutput | None = None
    opposition_research: ResearchOutput | None = None
    analyst_report: AnalystReport | None = None
    judge_result: JudgeVerdict | None = None
    errors: list[NodeErrorRecord] = Field(default_factory=list)
    metadata: WorkflowMetadata = Field(default_factory=WorkflowMetadata)


class InvestigationSummaryDTO(BaseModel):
    """Compact summary item returned in investigation history listings."""

    investigation_id: str
    claim: str
    normalized_claim: str | None = None
    category: str | None = None
    category_confidence: float | None = None
    category_reason: str | None = None
    status: str
    verdict: str | None = None
    confidence: float | None = None
    summary: str | None = None
    started_at: str
    completed_at: str | None = None
    duration_ms: float | None = None
    evidence_count: int = 0


class InvestigationDetailDTO(BaseModel):
    """Full investigation report returned by ``GET /api/investigations/{id}``."""

    investigation_id: str
    claim: str
    normalized_claim: str | None = None
    category: str | None = None
    category_confidence: float | None = None
    category_reason: str | None = None
    status: str
    verdict: str | None = None
    confidence: float | None = None
    summary: str | None = None
    started_at: str
    completed_at: str | None = None
    duration_ms: float | None = None
    error_message: str | None = None
    evidence: list[EvidenceRecordDTO] = Field(default_factory=list)
    agent_logs: list[AgentLogDTO] = Field(default_factory=list)
    report: InvestigationReportPayload | None = None
