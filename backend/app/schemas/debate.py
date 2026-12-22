"""Pydantic schemas for debate arguments, evidence references, and agent roles."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field

from app.schemas.evidence import EvidenceStance


class AgentRole(str, Enum):
    """Specialized agent roles in the VeritasAI multi-agent system."""

    PRO_RESEARCHER = "PRO_RESEARCHER"
    CON_RESEARCHER = "CON_RESEARCHER"
    CRITICAL_ANALYST = "CRITICAL_ANALYST"
    JUDGE = "JUDGE"


class EvidenceReference(BaseModel):
    """Grounded reference linking an argument or verdict to a retrieved EvidenceItem.

    ``source_url`` is populated strictly by deterministic post-validation from the
    evidence registry and is never trusted from raw LLM output.
    """

    evidence_id: str = Field(..., examples=["EVID-001"])
    relevance_explanation: str = Field(
        ...,
        description="Explanation of why this retrieved evidence item matters.",
    )
    source_url: str | None = Field(
        default=None,
        description="Canonical URL resolved from the verified EvidenceItem registry.",
    )


class DebateArgument(BaseModel):
    """Structured argument produced by PRO or CON Researcher agents."""

    argument_id: str = Field(..., examples=["PRO-01"])
    agent_role: AgentRole
    stance: EvidenceStance
    claim_text: str = Field(..., description="Core argumentative point.")
    reasoning: str = Field(..., description="Evidence-grounded explanation.")
    evidence_references: list[EvidenceReference] = Field(default_factory=list)
    limitations: str | None = Field(
        default=None,
        description="Caveats, scope limits, or weaknesses of this argument.",
    )
    target_argument_id: str | None = Field(
        default=None,
        description="Optional ID of an opposing argument addressed in rebuttal rounds.",
    )
