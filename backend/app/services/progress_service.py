"""Real-time workflow progress tracking and WebSocket broadcasting service.

Responsibilities:
    - Execute the unmodified Phase 4 LangGraph ``build_workflow()`` via ``astream``
      so every node transition emits real WebSocket progress events.
    - Wrap injected agent callables non-invasively with lightweight observer
      proxies so PRO/CON parallel start, discovered evidence, analyst audits,
      and judge verdicts stream immediately without modifying agent or graph code.
    - Track monotonic stage progress percentages (0 -> 10 -> 25 -> 40 -> 55 -> 70 -> 90 -> 100).
"""

from __future__ import annotations

import asyncio
import time
import uuid
from typing import Any

from app.core.logging import get_logger
from app.graph.nodes import WorkflowDependencies, _accepts_kwarg
from app.graph.state import InvestigationState, WorkflowMetadata, WorkflowStatus
from app.graph.workflow import build_workflow
from app.schemas.agent import AgentResponse, AnalystReport, JudgeVerdict, ResearchOutput
from app.schemas.category import ClaimCategory
from app.utils.time import utc_now_iso
from app.websocket.broadcaster import EventBroadcaster, get_event_broadcaster
from app.websocket.events import WebSocketEventType

logger = get_logger(__name__)


class _ObservedAgentProxy:
    """Non-invasive async proxy wrapping a Phase 3 agent to publish live WS events."""

    def __init__(
        self,
        *,
        delegate: Any,
        role_name: str,
        investigation_id: str,
        broadcaster: EventBroadcaster,
        on_start_event: WebSocketEventType,
        on_complete_event: WebSocketEventType,
        progress_tracker: _ProgressTracker,
        is_researcher: bool = False,
        is_analyst: bool = False,
        is_judge: bool = False,
    ) -> None:
        self._delegate = delegate
        self._role_name = role_name
        self._investigation_id = investigation_id
        self._broadcaster = broadcaster
        self._on_start_event = on_start_event
        self._on_complete_event = on_complete_event
        self._tracker = progress_tracker
        self._is_researcher = is_researcher
        self._is_analyst = is_analyst
        self._is_judge = is_judge

    async def run(self, *args: Any, **kwargs: Any) -> AgentResponse[Any]:
        start_time = time.perf_counter()
        start_progress = await self._tracker.on_agent_started(self._role_name)
        await self._broadcaster.publish(
            event_type=self._on_start_event,
            investigation_id=self._investigation_id,
            agent=self._role_name,
            status="RUNNING",
            message=f"{self._pretty_name()} started.",
            progress=start_progress,
        )

        try:
            call_kwargs = dict(kwargs)
            if "category" in call_kwargs and not _accepts_kwarg(self._delegate.run, "category"):
                call_kwargs.pop("category", None)
            response: AgentResponse[Any] = await self._delegate.run(*args, **call_kwargs)
        except Exception as exc:
            await self._broadcaster.publish(
                event_type=WebSocketEventType.ERROR,
                investigation_id=self._investigation_id,
                agent=self._role_name,
                status="FAILED",
                message=f"{self._pretty_name()} encountered an error: {exc}",
                progress=self._tracker.current_progress,
                payload={"error": str(exc)},
            )
            raise

        duration_ms = response.duration_ms or round((time.perf_counter() - start_time) * 1000, 2)

        if not response.success or response.data is None:
            await self._broadcaster.publish(
                event_type=WebSocketEventType.WARNING,
                investigation_id=self._investigation_id,
                agent=self._role_name,
                status="WARNING",
                message=response.error or f"{self._pretty_name()} returned incomplete output.",
                progress=self._tracker.current_progress,
                payload={"duration_ms": duration_ms},
            )
            return response

        if self._is_researcher and isinstance(response.data, ResearchOutput):
            unique_items = [
                item for item in response.retrieved_evidence if not item.is_duplicate
            ]
            if unique_items:
                publishers = list(dict.fromkeys(item.publisher for item in unique_items))
                ev_progress = await self._tracker.advance_to(
                    min(38, self._tracker.current_progress + 5)
                )
                await self._broadcaster.publish(
                    event_type=WebSocketEventType.EVIDENCE_FOUND,
                    investigation_id=self._investigation_id,
                    agent=self._role_name,
                    status="INFO",
                    message=(
                        f"{self._pretty_name()} found {len(unique_items)} unique source(s) "
                        f"from {', '.join(publishers[:3])}."
                    ),
                    progress=ev_progress,
                    payload={
                        "sources_count": len(unique_items),
                        "publishers": publishers,
                    },
                )

            done_progress = await self._tracker.on_researcher_completed()
            await self._broadcaster.publish(
                event_type=self._on_complete_event,
                investigation_id=self._investigation_id,
                agent=self._role_name,
                status="COMPLETED",
                message=(
                    f"{self._pretty_name()} completed "
                    f"({len(unique_items)} unique sources in {round(duration_ms)} ms)."
                ),
                progress=done_progress,
                payload={
                    "duration_ms": duration_ms,
                    "sources_count": len(unique_items),
                    "insufficient_evidence": response.data.insufficient_evidence,
                },
            )
            from_node = "pro_researcher" if self._role_name == "PRO_RESEARCHER" else "con_researcher"
            publishers = list(dict.fromkeys(item.publisher for item in unique_items))
            evidence_ids = [item.evidence_id for item in unique_items]
            await self._broadcaster.publish(
                event_type=WebSocketEventType.NODE_TRANSFER,
                investigation_id=self._investigation_id,
                agent=self._role_name,
                status="COMPLETED",
                message=f"{self._pretty_name()} dispatched {len(unique_items)} source(s) to Evidence Merging.",
                progress=done_progress,
                payload={
                    "transfer_id": str(uuid.uuid4()),
                    "from_node": from_node,
                    "to_node": "merge_evidence",
                    "data_type": "evidence_batch",
                    "item_count": len(unique_items),
                    "evidence_ids": evidence_ids,
                    "publishers": publishers,
                    "queries": response.data.queries_used,
                    "verdict": None,
                    "confidence": response.data.confidence,
                    "override_applied": False,
                },
            )
            return response

        if self._is_analyst and isinstance(response.data, AnalystReport):
            report = response.data
            done_progress = await self._tracker.advance_to(70)
            await self._broadcaster.publish(
                event_type=self._on_complete_event,
                investigation_id=self._investigation_id,
                agent=self._role_name,
                status="COMPLETED",
                message=(
                    "Critical Analyst finished auditing sources "
                    f"(follow-up needed: {'yes' if report.needs_followup_research else 'no'})."
                ),
                progress=done_progress,
                payload={
                    "duration_ms": duration_ms,
                    "needs_followup_research": report.needs_followup_research,
                    "followup_queries": report.followup_queries,
                    "weak_count": len(report.weak_evidence_ids),
                    "duplicate_count": len(report.duplicate_evidence_ids),
                },
            )
            if report.needs_followup_research and await self._tracker.mark_followup_started():
                fu_progress = await self._tracker.advance_to(75)
                await self._broadcaster.publish(
                    event_type=WebSocketEventType.FOLLOW_UP_STARTED,
                    investigation_id=self._investigation_id,
                    agent="TARGETED_SEARCH",
                    status="RUNNING",
                    message="Targeted follow-up research initiated to close evidence gaps.",
                    progress=fu_progress,
                    payload={"queries": report.followup_queries},
                )
                await self._broadcaster.publish(
                    event_type=WebSocketEventType.NODE_TRANSFER,
                    investigation_id=self._investigation_id,
                    agent="CRITICAL_ANALYST",
                    status="COMPLETED",
                    message=f"Critical Analyst requested {len(report.followup_queries)} targeted follow-up query(ies).",
                    progress=fu_progress,
                    payload={
                        "transfer_id": str(uuid.uuid4()),
                        "from_node": "critical_analyst",
                        "to_node": "targeted_research",
                        "data_type": "followup_queries",
                        "item_count": len(report.followup_queries),
                        "evidence_ids": [],
                        "publishers": [],
                        "queries": report.followup_queries,
                        "verdict": None,
                        "confidence": None,
                        "override_applied": False,
                    },
                )
            else:
                await self._broadcaster.publish(
                    event_type=WebSocketEventType.NODE_TRANSFER,
                    investigation_id=self._investigation_id,
                    agent="CRITICAL_ANALYST",
                    status="COMPLETED",
                    message="Critical Analyst forwarded audited evidence to Judge.",
                    progress=done_progress,
                    payload={
                        "transfer_id": str(uuid.uuid4()),
                        "from_node": "critical_analyst",
                        "to_node": "judge",
                        "data_type": "analyst_audit",
                        "item_count": len(report.source_audits),
                        "evidence_ids": [a.evidence_id for a in report.source_audits],
                        "publishers": [],
                        "queries": [],
                        "verdict": None,
                        "confidence": None,
                        "override_applied": False,
                    },
                )
            return response

        if self._is_judge and isinstance(response.data, JudgeVerdict):
            verdict = response.data
            done_progress = await self._tracker.advance_to(90)
            await self._broadcaster.publish(
                event_type=self._on_complete_event,
                investigation_id=self._investigation_id,
                agent=self._role_name,
                status="COMPLETED",
                message=f"Judge rendered verdict: {verdict.verdict.value}.",
                progress=done_progress,
                payload={
                    "duration_ms": duration_ms,
                    "verdict": verdict.verdict.value,
                    "confidence": verdict.confidence,
                    "override_applied": verdict.override_applied,
                },
            )
            await self._broadcaster.publish(
                event_type=WebSocketEventType.NODE_TRANSFER,
                investigation_id=self._investigation_id,
                agent=self._role_name,
                status="COMPLETED",
                message=f"Judge delivered {verdict.verdict.value} verdict ({round(verdict.confidence * 100)}%).",
                progress=done_progress,
                payload={
                    "transfer_id": str(uuid.uuid4()),
                    "from_node": "judge",
                    "to_node": "final_verdict",
                    "data_type": "final_verdict",
                    "item_count": len(verdict.evidence_references),
                    "evidence_ids": [ref.evidence_id for ref in verdict.evidence_references],
                    "publishers": [],
                    "queries": [],
                    "verdict": verdict.verdict.value,
                    "confidence": verdict.confidence,
                    "override_applied": verdict.override_applied,
                },
            )
            return response

        return response

    def _pretty_name(self) -> str:
        return {
            "PRO_RESEARCHER": "PRO Researcher",
            "CON_RESEARCHER": "CON Researcher",
            "CRITICAL_ANALYST": "Critical Analyst",
            "JUDGE": "Judge",
        }.get(self._role_name, self._role_name)


class _ProgressTracker:
    """Thread/task-safe monotonic progress coordinator for parallel agents."""

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self.current_progress = 0
        self._researchers_completed = 0
        self._followup_triggered = False

    async def advance_to(self, target: int) -> int:
        async with self._lock:
            self.current_progress = max(self.current_progress, min(100, target))
            return self.current_progress

    async def on_agent_started(self, role_name: str) -> int:
        targets = {
            "PRO_RESEARCHER": 15,
            "CON_RESEARCHER": 15,
            "CRITICAL_ANALYST": 60,
            "JUDGE": 82,
        }
        return await self.advance_to(targets.get(role_name, self.current_progress))

    async def on_researcher_completed(self) -> int:
        async with self._lock:
            self._researchers_completed += 1
            target = 25 if self._researchers_completed == 1 else 40
            self.current_progress = max(self.current_progress, target)
            return self.current_progress

    async def mark_followup_started(self) -> bool:
        async with self._lock:
            if self._followup_triggered:
                return False
            self._followup_triggered = True
            return True


class ProgressService:
    """Streams real-time WebSocket progress while running the LangGraph workflow."""

    def __init__(self, broadcaster: EventBroadcaster | None = None) -> None:
        self._broadcaster = broadcaster or get_event_broadcaster()

    def _instrument_dependencies(
        self,
        *,
        investigation_id: str,
        base_deps: WorkflowDependencies,
        tracker: _ProgressTracker,
    ) -> WorkflowDependencies:
        return WorkflowDependencies(
            pro_researcher=_ObservedAgentProxy(  # type: ignore[arg-type]
                delegate=base_deps.pro_researcher,
                role_name="PRO_RESEARCHER",
                investigation_id=investigation_id,
                broadcaster=self._broadcaster,
                on_start_event=WebSocketEventType.AGENT_STARTED,
                on_complete_event=WebSocketEventType.AGENT_COMPLETED,
                progress_tracker=tracker,
                is_researcher=True,
            ),
            con_researcher=_ObservedAgentProxy(  # type: ignore[arg-type]
                delegate=base_deps.con_researcher,
                role_name="CON_RESEARCHER",
                investigation_id=investigation_id,
                broadcaster=self._broadcaster,
                on_start_event=WebSocketEventType.AGENT_STARTED,
                on_complete_event=WebSocketEventType.AGENT_COMPLETED,
                progress_tracker=tracker,
                is_researcher=True,
            ),
            critical_analyst=_ObservedAgentProxy(  # type: ignore[arg-type]
                delegate=base_deps.critical_analyst,
                role_name="CRITICAL_ANALYST",
                investigation_id=investigation_id,
                broadcaster=self._broadcaster,
                on_start_event=WebSocketEventType.ANALYST_STARTED,
                on_complete_event=WebSocketEventType.ANALYST_COMPLETED,
                progress_tracker=tracker,
                is_analyst=True,
            ),
            judge=_ObservedAgentProxy(  # type: ignore[arg-type]
                delegate=base_deps.judge,
                role_name="JUDGE",
                investigation_id=investigation_id,
                broadcaster=self._broadcaster,
                on_start_event=WebSocketEventType.JUDGE_STARTED,
                on_complete_event=WebSocketEventType.JUDGE_COMPLETED,
                progress_tracker=tracker,
                is_judge=True,
            ),
            search_service=base_deps.search_service,
            evidence_processor=base_deps.evidence_processor,
            source_validator=base_deps.source_validator,
            credibility_service=base_deps.credibility_service,
            category_service=base_deps.category_service,
        )

    async def execute_with_progress(
        self,
        claim: str,
        *,
        investigation_id: str,
        dependencies: WorkflowDependencies | None = None,
        max_follow_up_rounds: int = 1,
        node_max_retries: int = 1,
        retry_base_delay_seconds: float = 0.05,
        category_result: ClaimCategory | None = None,
    ) -> InvestigationState:
        """Run the compiled LangGraph workflow via ``astream`` and broadcast live events."""
        base_deps = dependencies or WorkflowDependencies.create_default()
        tracker = _ProgressTracker()
        instrumented_deps = self._instrument_dependencies(
            investigation_id=investigation_id,
            base_deps=base_deps,
            tracker=tracker,
        )

        safe_follow_up_cap = max(0, min(max_follow_up_rounds, 1))
        initial_state = InvestigationState(
            investigation_id=investigation_id,
            claim=claim,
            category=category_result.category.value if category_result else None,
            category_confidence=category_result.confidence if category_result else None,
            category_reason=category_result.reason if category_result else None,
            classification=category_result,
            status=WorkflowStatus.RUNNING,
            progress=0,
            started_at=utc_now_iso(),
            metadata=WorkflowMetadata(
                follow_up_max_rounds=safe_follow_up_cap,
                node_retry_limit=max(0, node_max_retries),
                retry_base_delay_seconds=max(0.0, retry_base_delay_seconds),
            ),
        )

        await self._broadcaster.publish(
            event_type=WebSocketEventType.INVESTIGATION_STARTED,
            investigation_id=investigation_id,
            agent="SYSTEM",
            status="RUNNING",
            message="Investigation initialized. Preparing claim normalization.",
            progress=await tracker.advance_to(5),
            payload={"claim": claim},
        )

        compiled_graph = build_workflow(dependencies=instrumented_deps)
        latest_state: InvestigationState = initial_state

        async for chunk in compiled_graph.astream(initial_state, stream_mode="updates"):
            if not isinstance(chunk, dict):
                continue

            for node_name, node_output in chunk.items():
                latest_state = (
                    node_output
                    if isinstance(node_output, InvestigationState)
                    else InvestigationState.model_validate(node_output)
                )

                if node_name == "normalize_claim":
                    if latest_state.status == WorkflowStatus.FAILED:
                        err_msg = (
                            latest_state.errors[-1].message
                            if latest_state.errors
                            else "Claim normalization failed."
                        )
                        await self._broadcaster.publish(
                            event_type=WebSocketEventType.ERROR,
                            investigation_id=investigation_id,
                            agent="SYSTEM",
                            status="FAILED",
                            message=err_msg,
                            progress=100,
                        )
                    else:
                        norm_progress = await tracker.advance_to(10)
                        await self._broadcaster.publish(
                            event_type=WebSocketEventType.CLAIM_NORMALIZED,
                            investigation_id=investigation_id,
                            agent="SYSTEM",
                            status="COMPLETED",
                            message="Claim normalized. Classifying claim category.",
                            progress=norm_progress,
                            payload={"normalized_claim": latest_state.normalized_claim},
                        )
                        for target_node, target_label in (
                            ("pro_researcher", "PRO Researcher"),
                            ("con_researcher", "CON Researcher"),
                        ):
                            await self._broadcaster.publish(
                                event_type=WebSocketEventType.NODE_TRANSFER,
                                investigation_id=investigation_id,
                                agent="SYSTEM",
                                status="COMPLETED",
                                message=f"Dispatched normalized claim to {target_label}.",
                                progress=norm_progress,
                                payload={
                                    "transfer_id": str(uuid.uuid4()),
                                    "from_node": "normalize_claim",
                                    "to_node": target_node,
                                    "data_type": "normalized_claim",
                                    "item_count": 1,
                                    "evidence_ids": [],
                                    "publishers": [],
                                    "queries": [],
                                    "verdict": None,
                                    "confidence": None,
                                    "override_applied": False,
                                },
                            )

                elif node_name == "classify_claim":
                    conf_pct = (
                        int(round(latest_state.category_confidence * 100))
                        if latest_state.category_confidence is not None
                        else None
                    )
                    await self._broadcaster.publish(
                        event_type=WebSocketEventType.AGENT_PROGRESS,
                        investigation_id=investigation_id,
                        agent="CLASSIFIER",
                        status="COMPLETED",
                        message=(
                            f"Claim categorized as {latest_state.category}"
                            + (f" ({conf_pct}%)." if conf_pct is not None else ".")
                        ),
                        progress=await tracker.advance_to(12),
                        payload={
                            "category": latest_state.category,
                            "category_confidence": latest_state.category_confidence,
                            "category_reason": latest_state.category_reason,
                        },
                    )

                elif node_name == "merge_evidence":
                    meta = latest_state.metadata
                    await self._broadcaster.publish(
                        event_type=WebSocketEventType.EVIDENCE_PROCESSED,
                        investigation_id=investigation_id,
                        agent="SYSTEM",
                        status="INFO",
                        message=f"Processed {meta.total_sources_raw} raw evidence items.",
                        progress=await tracker.advance_to(50),
                        payload={"total_raw": meta.total_sources_raw},
                    )
                    merge_progress = await tracker.advance_to(55)
                    await self._broadcaster.publish(
                        event_type=WebSocketEventType.EVIDENCE_DEDUPLICATED,
                        investigation_id=investigation_id,
                        agent="SYSTEM",
                        status="COMPLETED",
                        message=(
                            f"Deduplicated evidence into {meta.total_sources_unique} unique "
                            f"sources ({meta.duplicate_count} duplicates filtered)."
                        ),
                        progress=merge_progress,
                        payload={
                            "total_unique": meta.total_sources_unique,
                            "duplicate_count": meta.duplicate_count,
                        },
                    )
                    unique_evidence = [
                        item for item in latest_state.all_evidence if not item.is_duplicate
                    ]
                    await self._broadcaster.publish(
                        event_type=WebSocketEventType.NODE_TRANSFER,
                        investigation_id=investigation_id,
                        agent="SYSTEM",
                        status="COMPLETED",
                        message=f"Merged {meta.total_sources_unique} unique source(s) for Critical Analyst.",
                        progress=merge_progress,
                        payload={
                            "transfer_id": str(uuid.uuid4()),
                            "from_node": "merge_evidence",
                            "to_node": "critical_analyst",
                            "data_type": "merged_evidence",
                            "item_count": meta.total_sources_unique,
                            "evidence_ids": [item.evidence_id for item in unique_evidence],
                            "publishers": list(dict.fromkeys(item.publisher for item in unique_evidence)),
                            "queries": [],
                            "verdict": None,
                            "confidence": None,
                            "override_applied": False,
                        },
                    )

                elif node_name == "targeted_research":
                    meta = latest_state.metadata
                    fu_done_progress = await tracker.advance_to(80)
                    await self._broadcaster.publish(
                        event_type=WebSocketEventType.FOLLOW_UP_COMPLETED,
                        investigation_id=investigation_id,
                        agent="TARGETED_SEARCH",
                        status="COMPLETED",
                        message=(
                            f"Targeted follow-up completed; registry now contains "
                            f"{meta.total_sources_unique} unique sources."
                        ),
                        progress=fu_done_progress,
                        payload={
                            "total_unique": meta.total_sources_unique,
                            "queries": meta.targeted_queries_run,
                        },
                    )
                    await self._broadcaster.publish(
                        event_type=WebSocketEventType.NODE_TRANSFER,
                        investigation_id=investigation_id,
                        agent="TARGETED_SEARCH",
                        status="COMPLETED",
                        message="Targeted follow-up evidence returned to Critical Analyst.",
                        progress=fu_done_progress,
                        payload={
                            "transfer_id": str(uuid.uuid4()),
                            "from_node": "targeted_research",
                            "to_node": "critical_analyst",
                            "data_type": "followup_evidence",
                            "item_count": meta.total_sources_unique,
                            "evidence_ids": [],
                            "publishers": [],
                            "queries": meta.targeted_queries_run,
                            "verdict": None,
                            "confidence": None,
                            "override_applied": False,
                        },
                    )

        return latest_state

    async def publish_completed(self, state: InvestigationState) -> None:
        """Broadcast final completion event after DB persistence has committed."""
        verdict = state.judge_result.verdict.value if state.judge_result else None
        event_type = (
            WebSocketEventType.ERROR
            if state.status == WorkflowStatus.FAILED
            else WebSocketEventType.INVESTIGATION_COMPLETED
        )
        message = (
            f"Investigation failed: {state.errors[-1].message}"
            if state.status == WorkflowStatus.FAILED and state.errors
            else f"Investigation completed with verdict: {verdict or 'UNKNOWN'}."
        )
        await self._broadcaster.publish(
            event_type=event_type,
            investigation_id=state.investigation_id,
            agent="SYSTEM",
            status=state.status.value,
            message=message,
            progress=100,
            payload={
                "verdict": verdict,
                "duration_ms": state.metadata.duration_ms,
                "total_sources_unique": state.metadata.total_sources_unique,
            },
        )

    async def publish_failure(self, investigation_id: str, error_message: str) -> None:
        """Broadcast an unhandled failure event."""
        await self._broadcaster.publish(
            event_type=WebSocketEventType.ERROR,
            investigation_id=investigation_id,
            agent="SYSTEM",
            status="FAILED",
            message=f"Investigation failed: {error_message}",
            progress=100,
            payload={"error": error_message},
        )
