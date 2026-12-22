"""Strongly typed Pydantic state schema for the VeritasAI LangGraph workflow.

All state fields use Pydantic models, enums, typed lists, or primitives—no raw
untyped dictionaries are used in the workflow state contract.
"""

from __future__ import annotations

import uuid
from enum import Enum

from pydantic import BaseModel, Field

from app.schemas.agent import AnalystReport, JudgeVerdict, ResearchOutput
from app.schemas.category import ClaimCategory
from app.schemas.evidence import EvidenceItem


class WorkflowStatus(str, Enum):
    """High-level execution lifecycle state of an investigation."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class NodeStatus(str, Enum):
    """Per-node execution outcome recorded in ``InvestigationState.logs``."""

    STARTED = "STARTED"
    COMPLETED = "COMPLETED"
    DEGRADED = "DEGRADED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"


class NodeLogEntry(BaseModel):
    """Structured lifecycle log record emitted by every workflow node."""

    node_name: str
    status: NodeStatus
    message: str
    timestamp: str
    duration_ms: float | None = Field(default=None, ge=0)
    attempt: int = Field(default=1, ge=1)
    detail: str | None = None


class NodeErrorRecord(BaseModel):
    """Structured error entry captured when a node encounters an exception or invalid output."""

    node_name: str
    error_type: str
    message: str
    timestamp: str
    recoverable: bool = True
    attempt: int = Field(default=1, ge=1)


class WorkflowMetadata(BaseModel):
    """Typed operational telemetry captured across the workflow run."""

    duration_ms: float | None = Field(default=None, ge=0)
    follow_up_max_rounds: int = Field(default=1, ge=0)
    node_retry_limit: int = Field(default=1, ge=0)
    retry_base_delay_seconds: float = Field(default=0.05, ge=0)
    total_sources_raw: int = Field(default=0, ge=0)
    total_sources_unique: int = Field(default=0, ge=0)
    duplicate_count: int = Field(default=0, ge=0)
    pro_duration_ms: float | None = Field(default=None, ge=0)
    con_duration_ms: float | None = Field(default=None, ge=0)
    targeted_queries_run: list[str] = Field(default_factory=list)
    judge_override_applied: bool = False
    model_name: str | None = None


class InvestigationState(BaseModel):
    """Shared typed state flowing through all LangGraph nodes.

    Fields align strictly with the Phase 4 orchestration contract and carry
    complete auditability (logs, errors, metadata, evidence, agent outputs).
    """

    investigation_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    claim: str
    normalized_claim: str = ""
    category: str | None = None
    category_confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    category_reason: str | None = None
    classification: ClaimCategory | None = None
    status: WorkflowStatus = WorkflowStatus.PENDING
    progress: int = Field(default=0, ge=0, le=100)
    started_at: str | None = None
    finished_at: str | None = None
    errors: list[NodeErrorRecord] = Field(default_factory=list)
    logs: list[NodeLogEntry] = Field(default_factory=list)
    support_research: ResearchOutput | None = None
    opposition_research: ResearchOutput | None = None
    analyst_report: AnalystReport | None = None
    judge_result: JudgeVerdict | None = None
    all_evidence: list[EvidenceItem] = Field(default_factory=list)
    deduplicated_evidence: list[EvidenceItem] = Field(default_factory=list)
    follow_up_required: bool = False
    follow_up_count: int = Field(default=0, ge=0)
    metadata: WorkflowMetadata = Field(default_factory=WorkflowMetadata)
