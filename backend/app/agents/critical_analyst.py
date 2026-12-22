"""Critical Analyst Agent — audits evidence quality and both researchers' reasoning.

Responsibilities:
    - Run deterministic Python pre-audits for duplicate evidence, duplicate domains,
      outdated sources (>5 years), weak evidence (<50 credibility), and ungrounded
      or missing argument citation IDs.
    - Use Gemini to evaluate logical fallacies, unsupported conclusions, semantic
      citation mismatches, asymmetry between sides, uncertainty, and follow-up need.
    - Merge deterministic and AI findings while stripping any fabricated Evidence IDs.

Inputs:
    - ``claim``, ``supporting_arguments``, ``opposing_arguments``, ``evidence_items``.

Outputs:
    - ``AgentResponse[AnalystReport]``.

Limitations:
    - Audits only retrieved snippets and structured arguments passed in; does not
      perform web searches itself (only recommends ``followup_queries``).

Example:
    >>> analyst = CriticalAnalystAgent(gemini_client=gemini)
    >>> report = await analyst.run(claim, pro_args, con_args, evidence_items)
"""

from __future__ import annotations

import json
import time
from collections import defaultdict
from collections.abc import Sequence
from datetime import datetime, timezone

from pydantic import BaseModel, Field

from app.agents.base_agent import BaseAgent
from app.agents.prompts import (
    ANALYST_AUDIT_PROMPT,
    ANALYST_SYSTEM_PROMPT,
    format_arguments_block,
    format_evidence_block,
)
from app.core.exceptions import AppException
from app.core.logging import get_logger
from app.schemas.agent import (
    AgentResponse,
    AnalystIssue,
    AnalystReport,
    IssueSeverity,
    SourceAuditItem,
)
from app.schemas.debate import AgentRole, DebateArgument
from app.schemas.evidence import CredibilityLevel, EvidenceItem
from app.services.credibility_service import _parse_publication_date
from app.utils.url_utils import extract_domain

logger = get_logger(__name__)

_OUTDATED_DAYS_THRESHOLD = 365 * 5
_WEAK_SCORE_THRESHOLD = 50


class _LLMAnalystOutput(BaseModel):
    overall_assessment: str
    source_quality_summary: str
    outdated_evidence_ids: list[str] = Field(default_factory=list)
    weak_evidence_ids: list[str] = Field(default_factory=list)
    logical_fallacies: list[AnalystIssue] = Field(default_factory=list)
    unsupported_conclusions: list[AnalystIssue] = Field(default_factory=list)
    citation_mismatches: list[AnalystIssue] = Field(default_factory=list)
    uncertainty_notes: list[str] = Field(default_factory=list)
    asymmetry_assessment: str
    needs_followup_research: bool = False
    followup_queries: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class CriticalAnalystAgent(BaseAgent):
    """Impartial forensic auditor evaluating sources and both researchers' arguments."""

    role = AgentRole.CRITICAL_ANALYST

    def _run_deterministic_audit(
        self,
        *,
        supporting_arguments: Sequence[DebateArgument],
        opposing_arguments: Sequence[DebateArgument],
        evidence_items: Sequence[EvidenceItem],
        reference_time: datetime | None = None,
    ) -> dict[str, object]:
        now = (reference_time or datetime.now(timezone.utc)).astimezone(timezone.utc)
        evidence_map = self.build_evidence_map(evidence_items)

        duplicate_ids: list[str] = []
        domain_buckets: dict[str, list[str]] = defaultdict(list)
        outdated_ids: list[str] = []
        weak_ids: list[str] = []
        source_audits: list[SourceAuditItem] = []

        for item in evidence_items:
            domain = (
                item.source_metadata.domain
                if item.source_metadata and item.source_metadata.domain
                else extract_domain(item.canonical_url) or "unknown"
            )
            if item.is_duplicate:
                duplicate_ids.append(item.evidence_id)
            else:
                domain_buckets[domain].append(item.evidence_id)

            is_outdated = False
            parsed_date = _parse_publication_date(item.publication_date)
            if parsed_date is not None and (now - parsed_date).days > _OUTDATED_DAYS_THRESHOLD:
                is_outdated = True
                outdated_ids.append(item.evidence_id)

            is_weak = (
                item.credibility_score < _WEAK_SCORE_THRESHOLD
                or item.credibility_level in {CredibilityLevel.LOW, CredibilityLevel.VERY_LOW}
            )
            if is_weak:
                weak_ids.append(item.evidence_id)

            quality_label = "Strong"
            if item.credibility_score < _WEAK_SCORE_THRESHOLD:
                quality_label = "Weak"
            elif item.credibility_score < 78:
                quality_label = "Moderate"

            notes: list[str] = []
            if item.is_duplicate:
                notes.append(f"Duplicate of {item.duplicate_of}.")
            if is_outdated:
                notes.append("Published more than 5 years ago.")
            if not item.publication_date:
                notes.append("Publication date unavailable.")

            source_audits.append(
                SourceAuditItem(
                    evidence_id=item.evidence_id,
                    domain=domain,
                    credibility_score=item.credibility_score,
                    is_duplicate=item.is_duplicate,
                    is_outdated=is_outdated,
                    quality_assessment=quality_label,
                    notes=" ".join(notes) if notes else None,
                )
            )

        duplicate_domains = {
            domain: ids for domain, ids in domain_buckets.items() if len(ids) > 1
        }

        citation_mismatches: list[AnalystIssue] = []
        for arg in [*supporting_arguments, *opposing_arguments]:
            if not arg.evidence_references:
                citation_mismatches.append(
                    AnalystIssue(
                        issue_type="missing_citation",
                        severity=IssueSeverity.HIGH,
                        description=f"Argument {arg.argument_id} cites no retrieved evidence.",
                        related_argument_ids=[arg.argument_id],
                    )
                )
                continue

            unknown_ids = [
                ref.evidence_id
                for ref in arg.evidence_references
                if ref.evidence_id not in evidence_map
            ]
            if unknown_ids:
                citation_mismatches.append(
                    AnalystIssue(
                        issue_type="unsupported_citation",
                        severity=IssueSeverity.HIGH,
                        description=(
                            f"Argument {arg.argument_id} references unknown Evidence IDs: "
                            f"{', '.join(unknown_ids)}."
                        ),
                        related_evidence_ids=unknown_ids,
                        related_argument_ids=[arg.argument_id],
                    )
                )

        return {
            "duplicate_evidence_ids": duplicate_ids,
            "duplicate_domains": duplicate_domains,
            "outdated_evidence_ids": outdated_ids,
            "weak_evidence_ids": weak_ids,
            "citation_mismatches": citation_mismatches,
            "source_audits": source_audits,
        }

    def _sanitize_issues(
        self,
        issues: Sequence[AnalystIssue],
        allowed_evidence_ids: set[str],
        warnings: list[str],
        *,
        preserve_unknown: bool = False,
    ) -> list[AnalystIssue]:
        cleaned: list[AnalystIssue] = []
        for issue in issues:
            if preserve_unknown:
                cleaned.append(issue)
                continue
            valid_ids, id_warnings = self.sanitize_evidence_ids(
                issue.related_evidence_ids,
                allowed_evidence_ids,
            )
            warnings.extend(id_warnings)
            cleaned.append(issue.model_copy(update={"related_evidence_ids": valid_ids}))
        return cleaned

    async def run(
        self,
        claim: str,
        supporting_arguments: Sequence[DebateArgument],
        opposing_arguments: Sequence[DebateArgument],
        evidence_items: Sequence[EvidenceItem],
        *,
        reference_time: datetime | None = None,
        category: str | None = None,
    ) -> AgentResponse[AnalystReport]:
        """Audit both sides' arguments and the underlying retrieved evidence registry."""
        start_time = time.perf_counter()
        cleaned_claim = claim.strip()
        if not cleaned_claim:
            return AgentResponse[AnalystReport](
                agent_role=self.role,
                success=False,
                error="Claim must not be empty.",
            )

        retrieved = list(evidence_items)
        allowed_ids = {item.evidence_id for item in retrieved}
        warnings: list[str] = []

        det = self._run_deterministic_audit(
            supporting_arguments=supporting_arguments,
            opposing_arguments=opposing_arguments,
            evidence_items=retrieved,
            reference_time=reference_time,
        )

        # If zero evidence was retrieved, avoid hallucinating an LLM critique.
        if not retrieved:
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            report = AnalystReport(
                overall_assessment="No retrieved evidence was available for auditing.",
                source_quality_summary="Zero sources retrieved; quality cannot be established.",
                source_audits=[],
                duplicate_evidence_ids=[],
                duplicate_domains={},
                outdated_evidence_ids=[],
                weak_evidence_ids=[],
                logical_fallacies=[],
                unsupported_conclusions=[],
                citation_mismatches=list(det["citation_mismatches"]),  # type: ignore[arg-type]
                uncertainty_notes=["No sources retrieved for either side of the claim."],
                asymmetry_assessment="Neither side has supporting evidence in the current registry.",
                needs_followup_research=True,
                followup_queries=[f"{cleaned_claim} primary source", f"{cleaned_claim} fact check"],
                limitations=["Analysis cannot proceed without retrieved evidence items."],
            )
            return AgentResponse[AnalystReport](
                agent_role=self.role,
                success=True,
                data=report,
                duration_ms=duration_ms,
                warnings=["No evidence items supplied to Critical Analyst."],
                retrieved_evidence=retrieved,
            )

        try:
            pre_audit_summary = json.dumps(
                {
                    "duplicate_evidence_ids": det["duplicate_evidence_ids"],
                    "duplicate_domains": det["duplicate_domains"],
                    "outdated_evidence_ids": det["outdated_evidence_ids"],
                    "weak_evidence_ids": det["weak_evidence_ids"],
                    "deterministic_citation_issues": [
                        issue.model_dump()
                        for issue in det["citation_mismatches"]  # type: ignore[attr-defined]
                    ],
                },
                indent=2,
            )

            claim_with_context = (
                f"{cleaned_claim}\n[Contextual Category (metadata only): {category}]"
                if category
                else cleaned_claim
            )
            prompt = self.render_prompt(
                ANALYST_AUDIT_PROMPT,
                claim=claim_with_context,
                pro_block=format_arguments_block(supporting_arguments, label="PRO RESEARCHER ARGUMENTS"),
                con_block=format_arguments_block(opposing_arguments, label="CON RESEARCHER ARGUMENTS"),
                evidence_block=format_evidence_block(retrieved),
                pre_audit_summary=pre_audit_summary,
            )

            llm_response = await self.generate_structured(
                prompt,
                _LLMAnalystOutput,
                system_instruction=ANALYST_SYSTEM_PROMPT,
                temperature=0.1,
            )
            raw = llm_response.data
            if raw is None:
                raise RuntimeError("Gemini returned empty structured analyst output.")

            llm_outdated, warn_out = self.sanitize_evidence_ids(
                raw.outdated_evidence_ids,
                allowed_ids,
            )
            llm_weak, warn_weak = self.sanitize_evidence_ids(
                raw.weak_evidence_ids,
                allowed_ids,
            )
            warnings.extend(warn_out + warn_weak)

            merged_outdated = list(dict.fromkeys([*det["outdated_evidence_ids"], *llm_outdated]))  # type: ignore[list-item]
            merged_weak = list(dict.fromkeys([*det["weak_evidence_ids"], *llm_weak]))  # type: ignore[list-item]

            sanitized_fallacies = self._sanitize_issues(raw.logical_fallacies, allowed_ids, warnings)
            sanitized_unsupported = self._sanitize_issues(
                raw.unsupported_conclusions,
                allowed_ids,
                warnings,
            )
            sanitized_llm_mismatches = self._sanitize_issues(
                raw.citation_mismatches,
                allowed_ids,
                warnings,
            )
            merged_mismatches = [
                *det["citation_mismatches"],  # type: ignore[misc]
                *sanitized_llm_mismatches,
            ]

            report = AnalystReport(
                overall_assessment=raw.overall_assessment.strip(),
                source_quality_summary=raw.source_quality_summary.strip(),
                source_audits=list(det["source_audits"]),  # type: ignore[arg-type]
                duplicate_evidence_ids=list(det["duplicate_evidence_ids"]),  # type: ignore[arg-type]
                duplicate_domains=dict(det["duplicate_domains"]),  # type: ignore[arg-type]
                outdated_evidence_ids=merged_outdated,
                weak_evidence_ids=merged_weak,
                logical_fallacies=sanitized_fallacies,
                unsupported_conclusions=sanitized_unsupported,
                citation_mismatches=merged_mismatches,
                uncertainty_notes=raw.uncertainty_notes,
                asymmetry_assessment=raw.asymmetry_assessment.strip(),
                needs_followup_research=raw.needs_followup_research,
                followup_queries=[q.strip() for q in raw.followup_queries if q.strip()][:2],
                limitations=raw.limitations,
            )

            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            return AgentResponse[AnalystReport](
                agent_role=self.role,
                success=True,
                data=report,
                model=llm_response.model,
                usage=llm_response.usage,
                duration_ms=duration_ms,
                warnings=warnings,
                retrieved_evidence=retrieved,
            )
        except AppException as exc:
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            logger.error("critical_analyst_failed", code=exc.code, error=exc.message)
            return AgentResponse[AnalystReport](
                agent_role=self.role,
                success=False,
                error=exc.message,
                duration_ms=duration_ms,
                warnings=warnings,
                retrieved_evidence=retrieved,
            )
        except Exception as exc:
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            logger.exception("critical_analyst_unexpected_error", error=str(exc))
            return AgentResponse[AnalystReport](
                agent_role=self.role,
                success=False,
                error=f"Critical Analyst failed: {exc}",
                duration_ms=duration_ms,
                warnings=warnings,
                retrieved_evidence=retrieved,
            )
