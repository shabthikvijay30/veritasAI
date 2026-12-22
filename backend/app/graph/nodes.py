"""LangGraph node implementations with per-node retries, logging, and ID-safe evidence merging."""

from __future__ import annotations

import asyncio
import inspect
import re
import time
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, TypeVar

from app.agents import (
    ConResearcherAgent,
    CriticalAnalystAgent,
    JudgeAgent,
    ProResearcherAgent,
)
from app.config import Settings, get_settings
from app.core.logging import get_logger
from app.graph.state import (
    InvestigationState,
    NodeErrorRecord,
    NodeLogEntry,
    NodeStatus,
    WorkflowStatus,
)
from app.schemas.agent import (
    AgentResponse,
    AnalystReport,
    ConfidenceLevel,
    JudgeVerdict,
    ResearchOutput,
    VerdictType,
)
from app.schemas.debate import DebateArgument
from app.schemas.evidence import EvidenceItem, EvidenceStance
from app.services.category_service import (
    CategoryService,
    get_category_service,
)
from app.services.credibility_service import CredibilityService
from app.services.evidence_processor import EvidenceProcessor, _text_fingerprint
from app.services.gemini_client import GeminiClient
from app.services.search_service import SearchService
from app.services.source_validator import SourceValidator
from app.services.tavily_client import TavilyClient
from app.utils.time import utc_now_iso
from app.utils.url_utils import normalize_url

logger = get_logger(__name__)

T = TypeVar("T")

_WHITESPACE_RE = re.compile(r"\s+")
_REPEAT_EXCL_RE = re.compile(r"!{2,}")
_REPEAT_QUEST_RE = re.compile(r"\?{2,}")
_REPEAT_DOT_RE = re.compile(r"\.{2,}")


@dataclass
class WorkflowDependencies:
    """Injectable agents and services powering the LangGraph workflow."""

    pro_researcher: ProResearcherAgent
    con_researcher: ConResearcherAgent
    critical_analyst: CriticalAnalystAgent
    judge: JudgeAgent
    search_service: SearchService
    evidence_processor: EvidenceProcessor
    source_validator: SourceValidator
    credibility_service: CredibilityService
    category_service: CategoryService | None = None

    @classmethod
    def create_default(cls, settings: Settings | None = None) -> WorkflowDependencies:
        """Instantiate default Phase 2 services and Phase 3 agents with shared Settings."""
        resolved_settings = settings or get_settings()
        source_validator = SourceValidator()
        credibility_service = CredibilityService()
        evidence_processor = EvidenceProcessor(
            source_validator=source_validator,
            credibility_service=credibility_service,
        )
        tavily_client = TavilyClient(settings=resolved_settings)
        search_service = SearchService(
            tavily_client=tavily_client,
            settings=resolved_settings,
        )
        gemini_client = GeminiClient(settings=resolved_settings)
        category_service = CategoryService(gemini_client=gemini_client)
        return cls(
            pro_researcher=ProResearcherAgent(
                gemini_client=gemini_client,
                search_service=search_service,
                evidence_processor=evidence_processor,
                source_validator=source_validator,
                credibility_service=credibility_service,
            ),
            con_researcher=ConResearcherAgent(
                gemini_client=gemini_client,
                search_service=search_service,
                evidence_processor=evidence_processor,
                source_validator=source_validator,
                credibility_service=credibility_service,
            ),
            critical_analyst=CriticalAnalystAgent(
                gemini_client=gemini_client,
                search_service=search_service,
                evidence_processor=evidence_processor,
                source_validator=source_validator,
                credibility_service=credibility_service,
            ),
            judge=JudgeAgent(
                gemini_client=gemini_client,
                search_service=search_service,
                evidence_processor=evidence_processor,
                source_validator=source_validator,
                credibility_service=credibility_service,
            ),
            search_service=search_service,
            evidence_processor=evidence_processor,
            source_validator=source_validator,
            credibility_service=credibility_service,
            category_service=category_service,
        )


def _accepts_kwarg(fn: Callable[..., Any], kwarg_name: str) -> bool:
    """Return True if ``fn`` accepts ``kwarg_name`` either explicitly or via ``**kwargs``."""
    target = getattr(fn, "side_effect", None)
    check_fn = target if callable(target) else fn
    try:
        sig = inspect.signature(check_fn)
    except (TypeError, ValueError):
        return False
    for param in sig.parameters.values():
        if param.kind == inspect.Parameter.VAR_KEYWORD or param.name == kwarg_name:
            return True
    return False


def _normalize_claim_text(raw_claim: str) -> str:
    """Normalize whitespace and punctuation while preserving claim meaning."""
    text = raw_claim.strip()
    if not text:
        return ""

    # Normalize curly quotes and unicode dashes.
    text = (
        text.replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u2014", " - ")
        .replace("\u2013", "-")
    )
    text = _WHITESPACE_RE.sub(" ", text).strip()
    text = _REPEAT_EXCL_RE.sub("!", text)
    text = _REPEAT_QUEST_RE.sub("?", text)
    text = _REPEAT_DOT_RE.sub(".", text)
    text = text.strip(" \t\r\n")
    return text


def _make_log(
    node_name: str,
    status: NodeStatus,
    message: str,
    *,
    duration_ms: float | None = None,
    attempt: int = 1,
    detail: str | None = None,
) -> NodeLogEntry:
    return NodeLogEntry(
        node_name=node_name,
        status=status,
        message=message,
        timestamp=utc_now_iso(),
        duration_ms=duration_ms,
        attempt=attempt,
        detail=detail,
    )


def _make_error(
    node_name: str,
    error_type: str,
    message: str,
    *,
    recoverable: bool = True,
    attempt: int = 1,
) -> NodeErrorRecord:
    return NodeErrorRecord(
        node_name=node_name,
        error_type=error_type,
        message=message,
        timestamp=utc_now_iso(),
        recoverable=recoverable,
        attempt=attempt,
    )


def _remap_arguments(
    arguments: Sequence[DebateArgument],
    id_map: dict[str, str],
) -> list[DebateArgument]:
    """Rewrite argument citation IDs to unified global registry IDs."""
    remapped: list[DebateArgument] = []
    for arg in arguments:
        new_refs = [
            ref.model_copy(update={"evidence_id": id_map.get(ref.evidence_id, ref.evidence_id)})
            for ref in arg.evidence_references
        ]
        remapped.append(arg.model_copy(update={"evidence_references": new_refs}))
    return remapped


def _remap_research_output(
    output: ResearchOutput | None,
    id_map: dict[str, str],
    evidence_lookup: dict[str, EvidenceItem],
) -> ResearchOutput | None:
    if output is None:
        return None
    new_sup_args = _remap_arguments(output.supporting_arguments, id_map)
    new_opp_args = _remap_arguments(output.opposing_arguments, id_map)
    new_evid_ids = list(dict.fromkeys(id_map.get(eid, eid) for eid in output.evidence_ids))
    new_ref_items = [
        evidence_lookup[eid]
        for eid in new_evid_ids
        if eid in evidence_lookup
    ]
    return output.model_copy(
        update={
            "supporting_arguments": new_sup_args,
            "opposing_arguments": new_opp_args,
            "evidence_ids": new_evid_ids,
            "referenced_evidence": new_ref_items,
        }
    )


def _merge_and_deduplicate(
    groups: Sequence[tuple[str, Sequence[EvidenceItem]]],
    *,
    credibility_service: CredibilityService,
    existing_all: Sequence[EvidenceItem] = (),
) -> tuple[list[EvidenceItem], list[EvidenceItem], dict[str, dict[str, str]], int, int]:
    """Merge named evidence groups into one collision-free global EVID-NNN registry.

    Existing primary items keep their assigned IDs so previously remapped debate
    citations stay 100% consistent when targeted follow-up research appends sources.
    """
    unique_items: list[EvidenceItem] = []
    duplicate_items: list[EvidenceItem] = []
    canonical_map: dict[str, str] = {}
    fingerprint_map: dict[str, str] = {}
    dup_counts: dict[str, int] = {}
    group_remaps: dict[str, dict[str, str]] = {label: {} for label, _ in groups}

    next_index = 1
    total_raw = 0

    # Seed registry with already-merged items so IDs remain stable across follow-up rounds.
    for item in existing_all:
        total_raw += 1
        if item.is_duplicate:
            duplicate_items.append(item)
            if item.duplicate_of:
                dup_counts[item.duplicate_of] = dup_counts.get(item.duplicate_of, 0) + 1
            continue
        unique_items.append(item)
        canonical_map[item.canonical_url] = item.evidence_id
        fp = _text_fingerprint(item.title, item.snippet)
        if fp and len(fp) > 25:
            fingerprint_map[fp] = item.evidence_id
        if item.evidence_id.startswith("EVID-"):
            suffix = item.evidence_id.split("-", 1)[1]
            if suffix.isdigit():
                next_index = max(next_index, int(suffix) + 1)

    for label, items in groups:
        remap = group_remaps[label]
        # Pass 1: track local primary -> global primary mapping for non-duplicates first.
        sorted_items = sorted(items, key=lambda it: (1 if it.is_duplicate else 0))
        for item in sorted_items:
            total_raw += 1
            try:
                canon = normalize_url(item.canonical_url or item.url)
            except ValueError:
                canon = item.canonical_url or item.url

            fp = _text_fingerprint(item.title, item.snippet)
            existing_primary = canonical_map.get(canon)
            if existing_primary is None and fp and len(fp) > 25:
                existing_primary = fingerprint_map.get(fp)

            if existing_primary is not None:
                dup_counts[existing_primary] = dup_counts.get(existing_primary, 0) + 1
                dup_id = f"{existing_primary}-DUP{dup_counts[existing_primary]}"
                remap[item.evidence_id] = existing_primary
                dup_item = item.model_copy(
                    update={
                        "evidence_id": dup_id,
                        "canonical_url": canon,
                        "is_duplicate": True,
                        "duplicate_of": existing_primary,
                    }
                )
                duplicate_items.append(dup_item)
                continue

            global_id = EvidenceProcessor.format_evidence_id(next_index)
            next_index += 1
            canonical_map[canon] = global_id
            if fp and len(fp) > 25:
                fingerprint_map[fp] = global_id
            remap[item.evidence_id] = global_id

            unique_items.append(
                item.model_copy(
                    update={
                        "evidence_id": global_id,
                        "canonical_url": canon,
                        "is_duplicate": False,
                        "duplicate_of": None,
                    }
                )
            )

    # Re-score primary items whose duplicate counts changed.
    for idx, item in enumerate(unique_items):
        count = dup_counts.get(item.evidence_id, 0)
        if count > 0 and item.source_metadata is not None:
            updated = credibility_service.score(
                source_category=item.source_type,
                publication_date=item.publication_date,
                is_https=item.source_metadata.is_https,
                domain_reputation=item.source_metadata.reputation_level,
                duplicate_count=count,
            )
            unique_items[idx] = item.model_copy(
                update={
                    "credibility_score": updated.score,
                    "credibility_level": updated.confidence_level,
                    "credibility_explanation": updated.explanation,
                }
            )

    all_items = unique_items + duplicate_items
    return all_items, unique_items, group_remaps, total_raw, len(duplicate_items)


async def _run_agent_with_retry(
    *,
    node_name: str,
    invoke: Callable[[], Awaitable[AgentResponse[T]]],
    max_retries: int,
    base_delay: float,
) -> tuple[AgentResponse[T] | None, list[NodeErrorRecord], int, float]:
    """Retry only the failing node invocation without restarting the whole workflow."""
    errors: list[NodeErrorRecord] = []
    start = time.perf_counter()
    attempts_allowed = max(1, max_retries + 1)

    for attempt in range(1, attempts_allowed + 1):
        try:
            response = await invoke()
            if response.success and response.data is not None:
                return response, errors, attempt, round((time.perf_counter() - start) * 1000, 2)

            err_msg = response.error or "Agent returned unsuccessful or empty structured output."
            errors.append(
                _make_error(
                    node_name,
                    "InvalidAgentResponse",
                    err_msg,
                    recoverable=True,
                    attempt=attempt,
                )
            )
            logger.warning(
                "node_agent_retry",
                node=node_name,
                attempt=attempt,
                error=err_msg,
            )
        except Exception as exc:
            errors.append(
                _make_error(
                    node_name,
                    type(exc).__name__,
                    str(exc),
                    recoverable=True,
                    attempt=attempt,
                )
            )
            logger.warning(
                "node_exception_retry",
                node=node_name,
                attempt=attempt,
                error_type=type(exc).__name__,
                error=str(exc),
            )

        if attempt < attempts_allowed and base_delay > 0:
            await asyncio.sleep(base_delay * (2 ** (attempt - 1)))

    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    return None, errors, attempts_allowed, duration_ms


class WorkflowNodes:
    """Container of async LangGraph node callables bound to injected dependencies."""

    def __init__(self, deps: WorkflowDependencies) -> None:
        self.deps = deps

    async def normalize_claim(self, state: InvestigationState) -> InvestigationState:
        """Node 1: Normalize whitespace and punctuation while preserving meaning."""
        node = "normalize_claim"
        start = time.perf_counter()
        logs = list(state.logs)
        errors = list(state.errors)
        logs.append(_make_log(node, NodeStatus.STARTED, "Normalizing submitted claim."))
        logger.info("node_started", node=node, investigation_id=state.investigation_id)

        try:
            normalized = _normalize_claim_text(state.claim)
            if not normalized:
                raise ValueError("Claim cannot be empty after normalization.")

            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            logs.append(
                _make_log(
                    node,
                    NodeStatus.COMPLETED,
                    "Claim normalized successfully.",
                    duration_ms=duration_ms,
                )
            )
            logger.info(
                "node_completed",
                node=node,
                investigation_id=state.investigation_id,
                duration_ms=duration_ms,
            )
            return state.model_copy(
                update={
                    "normalized_claim": normalized,
                    "status": WorkflowStatus.RUNNING,
                    "progress": 10,
                    "logs": logs,
                    "errors": errors,
                }
            )
        except Exception as exc:
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            errors.append(
                _make_error(node, type(exc).__name__, str(exc), recoverable=False, attempt=1)
            )
            logs.append(
                _make_log(
                    node,
                    NodeStatus.FAILED,
                    f"Claim normalization failed: {exc}",
                    duration_ms=duration_ms,
                )
            )
            logger.error("node_failed", node=node, error=str(exc))
            return state.model_copy(
                update={
                    "status": WorkflowStatus.FAILED,
                    "logs": logs,
                    "errors": errors,
                }
            )

    async def classify_claim(self, state: InvestigationState) -> InvestigationState:
        """Lightweight node: Classify the normalized claim into a canonical category."""
        node = "classify_claim"
        start = time.perf_counter()
        logs = list(state.logs)
        errors = list(state.errors)
        claim = state.normalized_claim or state.claim

        if state.classification is not None and state.category:
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            logs.append(
                _make_log(
                    node,
                    NodeStatus.COMPLETED,
                    f"Using pre-computed claim category: {state.category}.",
                    duration_ms=duration_ms,
                )
            )
            return state.model_copy(update={"progress": 12, "logs": logs})

        logs.append(_make_log(node, NodeStatus.STARTED, "Classifying submitted claim."))
        logger.info("node_started", node=node, investigation_id=state.investigation_id)

        try:
            service = self.deps.category_service or get_category_service()
            result = await service.classify(claim)
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            logs.append(
                _make_log(
                    node,
                    NodeStatus.COMPLETED,
                    f"Claim classified as {result.category.value} ({int(round(result.confidence * 100))}%).",
                    duration_ms=duration_ms,
                )
            )
            logger.info(
                "node_completed",
                node=node,
                investigation_id=state.investigation_id,
                category=result.category.value,
                confidence=result.confidence,
                duration_ms=duration_ms,
            )
            return state.model_copy(
                update={
                    "category": result.category.value,
                    "category_confidence": result.confidence,
                    "category_reason": result.reason,
                    "classification": result,
                    "progress": 12,
                    "logs": logs,
                    "errors": errors,
                }
            )
        except Exception as exc:
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            errors.append(
                _make_error(node, type(exc).__name__, str(exc), recoverable=True, attempt=1)
            )
            logs.append(
                _make_log(
                    node,
                    NodeStatus.DEGRADED,
                    f"Claim classification fell back to General: {exc}",
                    duration_ms=duration_ms,
                )
            )
            logger.warning("node_degraded", node=node, error=str(exc))
            return state.model_copy(
                update={
                    "category": "General",
                    "category_confidence": 0.4,
                    "category_reason": "Defaulted to General after classification error.",
                    "progress": 12,
                    "logs": logs,
                    "errors": errors,
                }
            )

    async def parallel_research(self, state: InvestigationState) -> InvestigationState:
        """Node 2: Execute PRO and CON researchers truly in parallel."""
        node = "parallel_research"
        start = time.perf_counter()
        logs = list(state.logs)
        errors = list(state.errors)
        meta = state.metadata

        logs.append(
            _make_log(node, NodeStatus.STARTED, "Launching PRO and CON researchers in parallel.")
        )
        logger.info("node_started", node=node, investigation_id=state.investigation_id)

        claim = state.normalized_claim or state.claim
        category_ctx = state.category

        def _invoke_pro():
            if _accepts_kwarg(self.deps.pro_researcher.run, "category"):
                return self.deps.pro_researcher.run(claim, category=category_ctx)
            return self.deps.pro_researcher.run(claim)

        def _invoke_con():
            if _accepts_kwarg(self.deps.con_researcher.run, "category"):
                return self.deps.con_researcher.run(claim, category=category_ctx)
            return self.deps.con_researcher.run(claim)

        pro_task = _run_agent_with_retry(
            node_name="pro_researcher",
            invoke=_invoke_pro,
            max_retries=meta.node_retry_limit,
            base_delay=meta.retry_base_delay_seconds,
        )
        con_task = _run_agent_with_retry(
            node_name="con_researcher",
            invoke=_invoke_con,
            max_retries=meta.node_retry_limit,
            base_delay=meta.retry_base_delay_seconds,
        )

        pro_tuple, con_tuple = await asyncio.gather(pro_task, con_task)
        pro_resp, pro_errors, pro_attempts, pro_dur = pro_tuple
        con_resp, con_errors, con_attempts, con_dur = con_tuple

        errors.extend(pro_errors)
        errors.extend(con_errors)

        support_output: ResearchOutput | None = pro_resp.data if pro_resp else None
        opposition_output: ResearchOutput | None = con_resp.data if con_resp else None

        degraded = support_output is None or opposition_output is None
        status = NodeStatus.DEGRADED if degraded else NodeStatus.COMPLETED
        duration_ms = round((time.perf_counter() - start) * 1000, 2)

        logs.append(
            _make_log(
                node,
                status,
                (
                    "Parallel research completed with partial failures."
                    if degraded
                    else "Parallel PRO and CON research completed."
                ),
                duration_ms=duration_ms,
                attempt=max(pro_attempts, con_attempts),
                detail=f"pro_ok={support_output is not None}, con_ok={opposition_output is not None}",
            )
        )
        logger.info(
            "node_completed" if not degraded else "node_degraded",
            node=node,
            investigation_id=state.investigation_id,
            duration_ms=duration_ms,
            pro_ok=support_output is not None,
            con_ok=opposition_output is not None,
        )

        updated_meta = meta.model_copy(
            update={
                "pro_duration_ms": pro_dur,
                "con_duration_ms": con_dur,
            }
        )
        return state.model_copy(
            update={
                "support_research": support_output,
                "opposition_research": opposition_output,
                "progress": 40,
                "logs": logs,
                "errors": errors,
                "metadata": updated_meta,
            }
        )

    async def merge_evidence(self, state: InvestigationState) -> InvestigationState:
        """Node 3: Merge PRO/CON evidence, deduplicate, and remap argument citations."""
        node = "merge_evidence"
        start = time.perf_counter()
        logs = list(state.logs)
        errors = list(state.errors)
        logs.append(_make_log(node, NodeStatus.STARTED, "Merging and deduplicating evidence."))
        logger.info("node_started", node=node, investigation_id=state.investigation_id)

        try:
            pro_items = (
                list(state.support_research.referenced_evidence)
                if state.support_research is not None
                else []
            )
            con_items = (
                list(state.opposition_research.referenced_evidence)
                if state.opposition_research is not None
                else []
            )

            all_items, unique_items, remaps, total_raw, dup_count = _merge_and_deduplicate(
                [("pro", pro_items), ("con", con_items)],
                credibility_service=self.deps.credibility_service,
            )
            evidence_lookup = {item.evidence_id: item for item in all_items}

            remapped_support = _remap_research_output(
                state.support_research,
                remaps["pro"],
                evidence_lookup,
            )
            remapped_opposition = _remap_research_output(
                state.opposition_research,
                remaps["con"],
                evidence_lookup,
            )

            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            logs.append(
                _make_log(
                    node,
                    NodeStatus.COMPLETED,
                    f"Merged {total_raw} items into {len(unique_items)} unique sources ({dup_count} duplicates).",
                    duration_ms=duration_ms,
                )
            )
            logger.info(
                "node_completed",
                node=node,
                investigation_id=state.investigation_id,
                total_raw=total_raw,
                total_unique=len(unique_items),
                duplicate_count=dup_count,
                duration_ms=duration_ms,
            )

            updated_meta = state.metadata.model_copy(
                update={
                    "total_sources_raw": total_raw,
                    "total_sources_unique": len(unique_items),
                    "duplicate_count": dup_count,
                }
            )
            return state.model_copy(
                update={
                    "support_research": remapped_support,
                    "opposition_research": remapped_opposition,
                    "all_evidence": all_items,
                    "deduplicated_evidence": unique_items,
                    "progress": 55,
                    "logs": logs,
                    "errors": errors,
                    "metadata": updated_meta,
                }
            )
        except Exception as exc:
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            errors.append(
                _make_error(node, type(exc).__name__, str(exc), recoverable=True, attempt=1)
            )
            logs.append(
                _make_log(
                    node,
                    NodeStatus.FAILED,
                    f"Evidence merge failed: {exc}",
                    duration_ms=duration_ms,
                )
            )
            logger.error("node_failed", node=node, error=str(exc))
            return state.model_copy(update={"logs": logs, "errors": errors})

    async def critical_analyst(self, state: InvestigationState) -> InvestigationState:
        """Node 4: Audit evidence quality and both researchers' arguments."""
        node = "critical_analyst"
        logs = list(state.logs)
        errors = list(state.errors)
        meta = state.metadata
        logs.append(_make_log(node, NodeStatus.STARTED, "Running Critical Analyst audit."))
        logger.info(
            "node_started",
            node=node,
            investigation_id=state.investigation_id,
            follow_up_count=state.follow_up_count,
        )

        pro_args = (
            state.support_research.supporting_arguments
            if state.support_research is not None
            else []
        )
        con_args = (
            state.opposition_research.opposing_arguments
            if state.opposition_research is not None
            else []
        )
        claim = state.normalized_claim or state.claim
        category_ctx = state.category

        def _invoke_analyst():
            if _accepts_kwarg(self.deps.critical_analyst.run, "category"):
                return self.deps.critical_analyst.run(
                    claim,
                    pro_args,
                    con_args,
                    state.all_evidence,
                    category=category_ctx,
                )
            return self.deps.critical_analyst.run(
                claim,
                pro_args,
                con_args,
                state.all_evidence,
            )

        resp, node_errors, attempts, duration_ms = await _run_agent_with_retry(
            node_name=node,
            invoke=_invoke_analyst,
            max_retries=meta.node_retry_limit,
            base_delay=meta.retry_base_delay_seconds,
        )
        errors.extend(node_errors)

        if resp is None or resp.data is None:
            logs.append(
                _make_log(
                    node,
                    NodeStatus.DEGRADED,
                    "Critical Analyst failed after retries; proceeding to Judge without follow-up.",
                    duration_ms=duration_ms,
                    attempt=attempts,
                )
            )
            logger.warning("node_degraded", node=node, investigation_id=state.investigation_id)
            return state.model_copy(
                update={
                    "analyst_report": state.analyst_report,
                    "follow_up_required": False,
                    "progress": 70,
                    "logs": logs,
                    "errors": errors,
                }
            )

        report: AnalystReport = resp.data
        logs.append(
            _make_log(
                node,
                NodeStatus.COMPLETED,
                "Critical Analyst audit completed.",
                duration_ms=duration_ms,
                attempt=attempts,
                detail=f"needs_followup={report.needs_followup_research}",
            )
        )
        logger.info(
            "node_completed",
            node=node,
            investigation_id=state.investigation_id,
            duration_ms=duration_ms,
            needs_followup=report.needs_followup_research,
        )

        return state.model_copy(
            update={
                "analyst_report": report,
                "follow_up_required": report.needs_followup_research,
                "progress": 70,
                "logs": logs,
                "errors": errors,
            }
        )

    async def targeted_research(self, state: InvestigationState) -> InvestigationState:
        """Node 5: Run one targeted gap-filling search round requested by Analyst."""
        node = "targeted_research"
        start = time.perf_counter()
        logs = list(state.logs)
        errors = list(state.errors)
        meta = state.metadata

        queries = [
            q.strip()
            for q in (state.analyst_report.followup_queries if state.analyst_report else [])
            if q and q.strip()
        ][:2]

        logs.append(
            _make_log(
                node,
                NodeStatus.STARTED,
                f"Executing targeted follow-up research ({len(queries)} queries).",
            )
        )
        logger.info(
            "node_started",
            node=node,
            investigation_id=state.investigation_id,
            queries_count=len(queries),
        )

        if not queries:
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            logs.append(
                _make_log(
                    node,
                    NodeStatus.SKIPPED,
                    "No targeted follow-up queries provided.",
                    duration_ms=duration_ms,
                )
            )
            return state.model_copy(
                update={
                    "follow_up_required": False,
                    "follow_up_count": state.follow_up_count + 1,
                    "logs": logs,
                    "errors": errors,
                }
            )

        attempts_allowed = max(1, meta.node_retry_limit + 1)
        new_items: list[EvidenceItem] = []
        search_succeeded = False
        attempt_used = 1

        for attempt in range(1, attempts_allowed + 1):
            attempt_used = attempt
            try:
                responses = await self.deps.search_service.search_many(queries)
                batch = self.deps.evidence_processor.process_responses(
                    responses,
                    stance=EvidenceStance.NEUTRAL,
                    start_index=1,
                    include_duplicates=True,
                )
                new_items = list(batch.items)
                search_succeeded = True
                break
            except Exception as exc:
                errors.append(
                    _make_error(node, type(exc).__name__, str(exc), recoverable=True, attempt=attempt)
                )
                logger.warning(
                    "node_exception_retry",
                    node=node,
                    attempt=attempt,
                    error=str(exc),
                )
                if attempt < attempts_allowed and meta.retry_base_delay_seconds > 0:
                    await asyncio.sleep(meta.retry_base_delay_seconds * (2 ** (attempt - 1)))

        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        if not search_succeeded:
            logs.append(
                _make_log(
                    node,
                    NodeStatus.DEGRADED,
                    "Targeted follow-up search failed; continuing with existing evidence.",
                    duration_ms=duration_ms,
                    attempt=attempt_used,
                )
            )
            return state.model_copy(
                update={
                    "follow_up_required": False,
                    "follow_up_count": state.follow_up_count + 1,
                    "logs": logs,
                    "errors": errors,
                }
            )

        all_items, unique_items, _remaps, total_raw, dup_count = _merge_and_deduplicate(
            [("targeted", new_items)],
            credibility_service=self.deps.credibility_service,
            existing_all=state.all_evidence,
        )

        logs.append(
            _make_log(
                node,
                NodeStatus.COMPLETED,
                f"Targeted research added sources; registry now has {len(unique_items)} unique items.",
                duration_ms=duration_ms,
                attempt=attempt_used,
            )
        )
        logger.info(
            "node_completed",
            node=node,
            investigation_id=state.investigation_id,
            total_unique=len(unique_items),
            duration_ms=duration_ms,
        )

        updated_meta = meta.model_copy(
            update={
                "total_sources_raw": total_raw,
                "total_sources_unique": len(unique_items),
                "duplicate_count": dup_count,
                "targeted_queries_run": [*meta.targeted_queries_run, *queries],
            }
        )
        return state.model_copy(
            update={
                "all_evidence": all_items,
                "deduplicated_evidence": unique_items,
                "follow_up_required": False,
                "follow_up_count": state.follow_up_count + 1,
                "progress": 65,
                "logs": logs,
                "errors": errors,
                "metadata": updated_meta,
            }
        )

    async def judge(self, state: InvestigationState) -> InvestigationState:
        """Node 6: Produce the final evidence-grounded JudgeVerdict."""
        node = "judge"
        logs = list(state.logs)
        errors = list(state.errors)
        meta = state.metadata
        logs.append(_make_log(node, NodeStatus.STARTED, "Evaluating evidence for final verdict."))
        logger.info("node_started", node=node, investigation_id=state.investigation_id)

        pro_args = (
            state.support_research.supporting_arguments
            if state.support_research is not None
            else []
        )
        con_args = (
            state.opposition_research.opposing_arguments
            if state.opposition_research is not None
            else []
        )
        claim = state.normalized_claim or state.claim
        category_ctx = state.category

        def _invoke_judge():
            if _accepts_kwarg(self.deps.judge.run, "category"):
                return self.deps.judge.run(
                    claim,
                    pro_args,
                    con_args,
                    state.all_evidence,
                    state.analyst_report,
                    category=category_ctx,
                )
            return self.deps.judge.run(
                claim,
                pro_args,
                con_args,
                state.all_evidence,
                state.analyst_report,
            )

        resp, node_errors, attempts, duration_ms = await _run_agent_with_retry(
            node_name=node,
            invoke=_invoke_judge,
            max_retries=meta.node_retry_limit,
            base_delay=meta.retry_base_delay_seconds,
        )
        errors.extend(node_errors)

        if resp is None or resp.data is None:
            fallback_verdict = JudgeVerdict(
                verdict=VerdictType.MIXED,
                summary="Verdict could not be generated reliably due to a Judge node failure.",
                reasoning=(
                    "The Judge agent failed after retries. Rather than returning an unverified "
                    "or fabricated conclusion, VeritasAI defaults to MIXED with 0% confidence."
                ),
                confidence=0.0,
                confidence_level=ConfidenceLevel.VERY_LOW,
                limitations=["Judge agent execution failed; see recorded workflow errors."],
                override_applied=True,
                override_reason="Judge node failed after configured retries.",
            )
            logs.append(
                _make_log(
                    node,
                    NodeStatus.FAILED,
                    "Judge node failed after retries; emitted safe MIXED fallback.",
                    duration_ms=duration_ms,
                    attempt=attempts,
                )
            )
            logger.error("node_failed", node=node, investigation_id=state.investigation_id)
            return state.model_copy(
                update={
                    "judge_result": fallback_verdict,
                    "progress": 90,
                    "logs": logs,
                    "errors": errors,
                    "metadata": meta.model_copy(update={"judge_override_applied": True}),
                }
            )

        verdict = resp.data
        logs.append(
            _make_log(
                node,
                NodeStatus.COMPLETED,
                f"Verdict rendered: {verdict.verdict.value} (confidence={verdict.confidence:.2f}).",
                duration_ms=duration_ms,
                attempt=attempts,
            )
        )
        logger.info(
            "node_completed",
            node=node,
            investigation_id=state.investigation_id,
            verdict=verdict.verdict.value,
            duration_ms=duration_ms,
        )

        return state.model_copy(
            update={
                "judge_result": verdict,
                "progress": 90,
                "logs": logs,
                "errors": errors,
                "metadata": meta.model_copy(
                    update={
                        "judge_override_applied": verdict.override_applied,
                        "model_name": resp.model or meta.model_name,
                    }
                ),
            }
        )

    async def complete_investigation(self, state: InvestigationState) -> InvestigationState:
        """Node 7: Finalize workflow state, status, progress, and total duration."""
        node = "complete_investigation"
        finished_iso = utc_now_iso()
        logs = list(state.logs)

        total_duration_ms: float | None = None
        if state.started_at:
            try:
                started_dt = datetime.fromisoformat(state.started_at)
                finished_dt = datetime.fromisoformat(finished_iso)
                if started_dt.tzinfo is None:
                    started_dt = started_dt.replace(tzinfo=timezone.utc)
                total_duration_ms = round(
                    max(0.0, (finished_dt - started_dt).total_seconds() * 1000),
                    2,
                )
            except ValueError:
                total_duration_ms = None

        final_status = (
            WorkflowStatus.FAILED
            if state.status == WorkflowStatus.FAILED
            else WorkflowStatus.COMPLETED
        )

        logs.append(
            _make_log(
                node,
                NodeStatus.COMPLETED,
                f"Investigation finalized with status {final_status.value}.",
                duration_ms=total_duration_ms,
            )
        )
        logger.info(
            "workflow_finalized",
            investigation_id=state.investigation_id,
            status=final_status.value,
            duration_ms=total_duration_ms,
        )

        return state.model_copy(
            update={
                "status": final_status,
                "progress": 100,
                "finished_at": finished_iso,
                "logs": logs,
                "metadata": state.metadata.model_copy(update={"duration_ms": total_duration_ms}),
            }
        )
