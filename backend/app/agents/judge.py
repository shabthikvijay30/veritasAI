"""Judge Agent — weighs evidence, debate arguments, and analyst audit into a verdict.

Responsibilities:
    - Produce exactly one verdict from: ``SUPPORTED``, ``REFUTED``, or ``MIXED``.
    - Generate a concise summary, transparent reasoning, calibrated confidence,
      decisive factors, limitations, and verified Evidence ID references.
    - Enforce deterministic post-validation guardrails: strip fabricated citations,
      resolve canonical URLs from the registry, and override unsupported
      SUPPORTED/REFUTED verdicts to ``MIXED`` when zero valid evidence survives.

Inputs:
    - ``claim``, ``supporting_arguments``, ``opposing_arguments``,
      ``evidence_items``, ``analyst_report``.

Outputs:
    - ``AgentResponse[JudgeVerdict]``.

Limitations:
    - Evaluates only the supplied evidence registry and debate artifacts.
    - Cannot guarantee absolute factual truth when sources are incomplete or outdated.

Example:
    >>> judge = JudgeAgent(gemini_client=gemini)
    >>> verdict = await judge.run(claim, pro_args, con_args, evidence, analyst_report)
"""

from __future__ import annotations

import json
import time
from collections.abc import Sequence

from pydantic import BaseModel, Field

from app.agents.base_agent import BaseAgent, confidence_to_level
from app.agents.prompts import (
    JUDGE_SYSTEM_PROMPT,
    JUDGE_VERDICT_PROMPT,
    format_arguments_block,
    format_evidence_block,
)
from app.core.exceptions import AppException
from app.core.logging import get_logger
from app.schemas.agent import (
    AgentResponse,
    AnalystReport,
    ConfidenceLevel,
    JudgeVerdict,
    VerdictType,
)
from app.schemas.debate import AgentRole, DebateArgument, EvidenceReference
from app.schemas.evidence import EvidenceItem

logger = get_logger(__name__)


class _LLMJudgeRef(BaseModel):
    evidence_id: str
    relevance_explanation: str


class _LLMJudgeOutput(BaseModel):
    verdict: VerdictType
    summary: str
    reasoning: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    limitations: list[str] = Field(default_factory=list)
    evidence_references: list[_LLMJudgeRef] = Field(default_factory=list)
    supporting_evidence_ids: list[str] = Field(default_factory=list)
    opposing_evidence_ids: list[str] = Field(default_factory=list)
    decisive_factors: list[str] = Field(default_factory=list)


class JudgeAgent(BaseAgent):
    """Final arbiter producing calibrated, citation-verified fact-check verdicts."""

    role = AgentRole.JUDGE

    async def run(
        self,
        claim: str,
        supporting_arguments: Sequence[DebateArgument],
        opposing_arguments: Sequence[DebateArgument],
        evidence_items: Sequence[EvidenceItem],
        analyst_report: AnalystReport | None = None,
        *,
        category: str | None = None,
    ) -> AgentResponse[JudgeVerdict]:
        """Synthesize all investigation artifacts into a single grounded JudgeVerdict."""
        start_time = time.perf_counter()
        cleaned_claim = claim.strip()
        if not cleaned_claim:
            return AgentResponse[JudgeVerdict](
                agent_role=self.role,
                success=False,
                error="Claim must not be empty.",
            )

        retrieved = list(evidence_items)
        unique_evidence = [item for item in retrieved if not item.is_duplicate]
        evidence_map = self.build_evidence_map(retrieved)
        allowed_ids = set(evidence_map.keys())
        warnings: list[str] = []

        # Guardrail: never ask the LLM to force SUPPORTED/REFUTED when zero evidence exists.
        if not unique_evidence:
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            verdict = JudgeVerdict(
                verdict=VerdictType.MIXED,
                summary="Retrieved evidence is inconclusive; unable to definitively support or refute this claim.",
                reasoning=(
                    "No unique external evidence items were retrieved for either side of the "
                    "claim. Under VeritasAI integrity rules, a definitive verdict cannot be forced "
                    "without verifiable supporting or contradictory sources."
                ),
                confidence=0.0,
                confidence_level=ConfidenceLevel.VERY_LOW,
                limitations=["Zero unique evidence sources were available for evaluation."],
                evidence_references=[],
                supporting_evidence_ids=[],
                opposing_evidence_ids=[],
                decisive_factors=["Absence of verifiable retrieved evidence."],
                override_applied=True,
                override_reason="No unique evidence items available.",
            )
            return AgentResponse[JudgeVerdict](
                agent_role=self.role,
                success=True,
                data=verdict,
                duration_ms=duration_ms,
                warnings=["Verdict set deterministically to MIXED (no evidence)."],
                retrieved_evidence=retrieved,
            )

        try:
            analyst_block = (
                json.dumps(analyst_report.model_dump(), indent=2)
                if analyst_report is not None
                else "[No Critical Analyst report provided.]"
            )
            claim_with_context = (
                f"{cleaned_claim}\n[Contextual Category (metadata only): {category}]"
                if category
                else cleaned_claim
            )
            prompt = self.render_prompt(
                JUDGE_VERDICT_PROMPT,
                claim=claim_with_context,
                pro_block=format_arguments_block(supporting_arguments, label="PRO RESEARCHER ARGUMENTS"),
                con_block=format_arguments_block(opposing_arguments, label="CON RESEARCHER ARGUMENTS"),
                analyst_block=analyst_block,
                evidence_block=format_evidence_block(retrieved),
            )

            llm_response = await self.generate_structured(
                prompt,
                _LLMJudgeOutput,
                system_instruction=JUDGE_SYSTEM_PROMPT,
                temperature=0.1,
            )
            raw = llm_response.data
            if raw is None:
                raise RuntimeError("Gemini returned empty structured judge output.")

            candidate_refs = [
                EvidenceReference(
                    evidence_id=ref.evidence_id,
                    relevance_explanation=ref.relevance_explanation,
                )
                for ref in raw.evidence_references
            ]
            sanitized_refs, ref_warnings = self.sanitize_evidence_references(
                candidate_refs,
                evidence_map,
            )
            supporting_ids, sup_warnings = self.sanitize_evidence_ids(
                raw.supporting_evidence_ids,
                allowed_ids,
            )
            opposing_ids, opp_warnings = self.sanitize_evidence_ids(
                raw.opposing_evidence_ids,
                allowed_ids,
            )
            warnings.extend(ref_warnings + sup_warnings + opp_warnings)

            final_verdict = raw.verdict
            final_confidence = max(0.0, min(1.0, raw.confidence))
            limitations = list(raw.limitations)
            override_applied = False
            override_reason: str | None = None

            # Guardrail: disallow SUPPORTED/REFUTED if zero valid citations survived.
            if final_verdict != VerdictType.MIXED and not sanitized_refs:
                override_applied = True
                override_reason = (
                    f"Overrode '{final_verdict.value}' to 'MIXED' because "
                    "no valid grounded Evidence IDs remained after citation validation."
                )
                final_verdict = VerdictType.MIXED
                final_confidence = min(final_confidence, 0.2)
                limitations.append(override_reason)
                warnings.append(override_reason)

            verdict = JudgeVerdict(
                verdict=final_verdict,
                summary=raw.summary.strip(),
                reasoning=raw.reasoning.strip(),
                confidence=final_confidence,
                confidence_level=confidence_to_level(final_confidence),
                limitations=limitations,
                evidence_references=sanitized_refs,
                supporting_evidence_ids=supporting_ids,
                opposing_evidence_ids=opposing_ids,
                decisive_factors=raw.decisive_factors,
                override_applied=override_applied,
                override_reason=override_reason,
            )

            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            return AgentResponse[JudgeVerdict](
                agent_role=self.role,
                success=True,
                data=verdict,
                model=llm_response.model,
                usage=llm_response.usage,
                duration_ms=duration_ms,
                warnings=warnings,
                retrieved_evidence=retrieved,
            )
        except AppException as exc:
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            logger.error("judge_agent_failed", code=exc.code, error=exc.message)
            return AgentResponse[JudgeVerdict](
                agent_role=self.role,
                success=False,
                error=exc.message,
                duration_ms=duration_ms,
                warnings=warnings,
                retrieved_evidence=retrieved,
            )
        except Exception as exc:
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            logger.exception("judge_agent_unexpected_error", error=str(exc))
            return AgentResponse[JudgeVerdict](
                agent_role=self.role,
                success=False,
                error=f"Judge Agent failed: {exc}",
                duration_ms=duration_ms,
                warnings=warnings,
                retrieved_evidence=retrieved,
            )
