"""CON Researcher Agent — investigates evidence opposing or challenging a claim.

Responsibilities:
    - Generate opposing/fact-check search queries (or use caller-provided queries).
    - Gather and process real web evidence through SearchService + EvidenceProcessor.
    - Identify contradictory evidence, alternative explanations, misleading
      interpretations, and missing context grounded strictly in Evidence IDs.
    - Explicitly report ``"No convincing contradictory evidence was found."`` when
      evidence is absent or inadequate.

Inputs:
    - ``claim`` (str)
    - Optional ``queries``, ``evidence_items``, ``opponent_arguments``,
      ``search_config``, ``evidence_start_index``.

Outputs:
    - ``AgentResponse[ResearchOutput]`` with ``opposing_arguments`` populated and
      retrieved evidence cleanly separated from AI analysis.

Limitations:
    - Reasons strictly over retrieved snippets; does not fetch full webpage text.
    - Does not assume the claim is false; reports absence of counter-evidence honestly.

Example:
    >>> agent = ConResearcherAgent(gemini_client=gemini, search_service=search)
    >>> result = await agent.run("5G towers cause viral infections.")
"""

from __future__ import annotations

import time
from collections.abc import Sequence

from pydantic import BaseModel, Field

from app.agents.base_agent import BaseAgent, confidence_to_level
from app.agents.prompts import (
    CON_ANALYSIS_PROMPT,
    CON_INSUFFICIENT_MESSAGE,
    CON_QUERY_PROMPT,
    CON_SYSTEM_PROMPT,
    format_arguments_block,
    format_evidence_block,
)
from app.core.exceptions import AppException
from app.core.logging import get_logger
from app.schemas.agent import AgentResponse, ConfidenceLevel, ResearchOutput
from app.schemas.debate import AgentRole, DebateArgument, EvidenceReference
from app.schemas.evidence import EvidenceItem, EvidenceStance
from app.schemas.search import SearchConfig
from app.services.category_service import category_search_prefix

logger = get_logger(__name__)


class _SearchQueryPlan(BaseModel):
    queries: list[str] = Field(default_factory=list, max_length=3)


class _LLMResearchRef(BaseModel):
    evidence_id: str
    relevance_explanation: str


class _LLMResearchArgument(BaseModel):
    claim_text: str
    reasoning: str
    evidence_references: list[_LLMResearchRef] = Field(default_factory=list)
    limitations: str | None = None
    target_argument_id: str | None = None


class _LLMResearchResult(BaseModel):
    findings_summary: str
    arguments: list[_LLMResearchArgument] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    insufficient_evidence: bool = False


class ConResearcherAgent(BaseAgent):
    """Specialized agent that searches for contradictory evidence and missing context."""

    role = AgentRole.CON_RESEARCHER

    async def _plan_queries(
        self,
        claim: str,
        *,
        category: str | None = None,
    ) -> list[str]:
        context_claim = (
            f"Category: {category}\nClaim: {claim}" if category else claim
        )
        prompt = self.render_prompt(CON_QUERY_PROMPT, claim=context_claim)
        prefix = category_search_prefix(category)
        try:
            response = await self.generate_structured(
                prompt,
                _SearchQueryPlan,
                system_instruction=CON_SYSTEM_PROMPT,
                temperature=0.2,
            )
            planned = [q.strip() for q in (response.data.queries if response.data else []) if q.strip()]
            if planned:
                if prefix and not planned[0].lower().startswith(prefix.lower()):
                    planned[0] = f"{prefix} fact check {planned[0]}"
                return planned[:2]
        except Exception as exc:
            logger.warning(
                "con_query_plan_fallback",
                agent_role=self.role.value,
                error=str(exc),
            )
        return [
            f"{prefix} fact check {claim}".strip()
            if prefix
            else f"{claim} fact check debunk"
        ]

    def _insufficient_output(
        self,
        *,
        queries_used: list[str],
        referenced_evidence: list[EvidenceItem],
        duplicate_count: int,
        limitations: list[str],
    ) -> ResearchOutput:
        return ResearchOutput(
            agent_role=self.role,
            stance=EvidenceStance.OPPOSING,
            supporting_arguments=[],
            opposing_arguments=[],
            referenced_evidence=referenced_evidence,
            evidence_ids=[item.evidence_id for item in referenced_evidence if not item.is_duplicate],
            findings_summary=CON_INSUFFICIENT_MESSAGE,
            limitations=limitations or ["Insufficient credible contradictory evidence retrieved."],
            confidence=0.0 if not referenced_evidence else 0.15,
            confidence_level=ConfidenceLevel.VERY_LOW,
            insufficient_evidence=True,
            queries_used=queries_used,
            duplicate_count=duplicate_count,
        )

    async def run(
        self,
        claim: str,
        *,
        queries: Sequence[str] | None = None,
        evidence_items: Sequence[EvidenceItem] | None = None,
        opponent_arguments: Sequence[DebateArgument] | None = None,
        search_config: SearchConfig | None = None,
        evidence_start_index: int = 1,
        category: str | None = None,
    ) -> AgentResponse[ResearchOutput]:
        """Investigate opposing evidence and missing context for ``claim``."""
        start_time = time.perf_counter()
        cleaned_claim = claim.strip()
        if not cleaned_claim:
            return AgentResponse[ResearchOutput](
                agent_role=self.role,
                success=False,
                error="Claim must not be empty.",
            )

        warnings: list[str] = []
        queries_used: list[str] = []
        retrieved: list[EvidenceItem] = []
        duplicate_count = 0

        try:
            if evidence_items is not None:
                retrieved = list(evidence_items)
                duplicate_count = sum(1 for item in retrieved if item.is_duplicate)
                queries_used = list(queries) if queries else []
            else:
                queries_used = (
                    [q.strip() for q in queries if q.strip()]
                    if queries
                    else await self._plan_queries(cleaned_claim, category=category)
                )
                batch = await self.gather_evidence(
                    queries_used,
                    stance=EvidenceStance.OPPOSING,
                    search_config=search_config,
                    start_index=evidence_start_index,
                )
                retrieved = list(batch.items)
                duplicate_count = batch.duplicate_count

            unique_evidence = [item for item in retrieved if not item.is_duplicate]
            if not unique_evidence:
                duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
                return AgentResponse[ResearchOutput](
                    agent_role=self.role,
                    success=True,
                    data=self._insufficient_output(
                        queries_used=queries_used,
                        referenced_evidence=retrieved,
                        duplicate_count=duplicate_count,
                        limitations=["Search returned no unique usable sources."],
                    ),
                    duration_ms=duration_ms,
                    warnings=["No unique evidence items available for opposing analysis."],
                    retrieved_evidence=retrieved,
                )

            evidence_map = self.build_evidence_map(retrieved)
            opponent_block = (
                format_arguments_block(opponent_arguments, label="SUPPORTING ARGUMENTS TO CHALLENGE")
                if opponent_arguments
                else "No supporting arguments provided (initial research round)."
            )
            claim_with_context = (
                f"{cleaned_claim}\n[Contextual Category (metadata only, do not bias): {category}]"
                if category
                else cleaned_claim
            )
            prompt = self.render_prompt(
                CON_ANALYSIS_PROMPT,
                claim=claim_with_context,
                evidence_block=format_evidence_block(unique_evidence),
                opponent_block=opponent_block,
                insufficient_message=CON_INSUFFICIENT_MESSAGE,
            )

            llm_response = await self.generate_structured(
                prompt,
                _LLMResearchResult,
                system_instruction=CON_SYSTEM_PROMPT,
            )
            raw = llm_response.data
            if raw is None:
                raise RuntimeError("Gemini returned empty structured research output.")

            validated_args: list[DebateArgument] = []
            referenced_ids: list[str] = []
            seen_ref_ids: set[str] = set()

            for idx, arg in enumerate(raw.arguments, start=1):
                candidate_refs = [
                    EvidenceReference(
                        evidence_id=ref.evidence_id,
                        relevance_explanation=ref.relevance_explanation,
                    )
                    for ref in arg.evidence_references
                ]
                sanitized_refs, ref_warnings = self.sanitize_evidence_references(
                    candidate_refs,
                    evidence_map,
                )
                warnings.extend(ref_warnings)

                if not sanitized_refs:
                    warnings.append(
                        f"Dropped CON argument #{idx} because it had no valid grounded citations."
                    )
                    continue

                for ref in sanitized_refs:
                    if ref.evidence_id not in seen_ref_ids:
                        seen_ref_ids.add(ref.evidence_id)
                        referenced_ids.append(ref.evidence_id)

                validated_args.append(
                    DebateArgument(
                        argument_id=f"CON-{len(validated_args) + 1:02d}",
                        agent_role=self.role,
                        stance=EvidenceStance.OPPOSING,
                        claim_text=arg.claim_text.strip(),
                        reasoning=arg.reasoning.strip(),
                        evidence_references=sanitized_refs,
                        limitations=arg.limitations,
                        target_argument_id=arg.target_argument_id,
                    )
                )

            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            if raw.insufficient_evidence or not validated_args:
                return AgentResponse[ResearchOutput](
                    agent_role=self.role,
                    success=True,
                    data=self._insufficient_output(
                        queries_used=queries_used,
                        referenced_evidence=retrieved,
                        duplicate_count=duplicate_count,
                        limitations=raw.limitations,
                    ),
                    model=llm_response.model,
                    usage=llm_response.usage,
                    duration_ms=duration_ms,
                    warnings=warnings,
                    retrieved_evidence=retrieved,
                )

            confidence = max(0.0, min(1.0, raw.confidence))
            output = ResearchOutput(
                agent_role=self.role,
                stance=EvidenceStance.OPPOSING,
                supporting_arguments=[],
                opposing_arguments=validated_args,
                referenced_evidence=retrieved,
                evidence_ids=referenced_ids,
                findings_summary=raw.findings_summary.strip(),
                limitations=raw.limitations,
                confidence=confidence,
                confidence_level=confidence_to_level(confidence),
                insufficient_evidence=False,
                queries_used=queries_used,
                duplicate_count=duplicate_count,
            )

            return AgentResponse[ResearchOutput](
                agent_role=self.role,
                success=True,
                data=output,
                model=llm_response.model,
                usage=llm_response.usage,
                duration_ms=duration_ms,
                warnings=warnings,
                retrieved_evidence=retrieved,
            )
        except AppException as exc:
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            logger.error("con_researcher_failed", code=exc.code, error=exc.message)
            return AgentResponse[ResearchOutput](
                agent_role=self.role,
                success=False,
                error=exc.message,
                duration_ms=duration_ms,
                warnings=warnings,
                retrieved_evidence=retrieved,
            )
        except Exception as exc:
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            logger.exception("con_researcher_unexpected_error", error=str(exc))
            return AgentResponse[ResearchOutput](
                agent_role=self.role,
                success=False,
                error=f"CON Researcher failed: {exc}",
                duration_ms=duration_ms,
                warnings=warnings,
                retrieved_evidence=retrieved,
            )
