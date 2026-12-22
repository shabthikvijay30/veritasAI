"""Public execution interface for running VeritasAI LangGraph investigations."""

from __future__ import annotations

import uuid

from app.core.logging import get_logger
from app.graph.nodes import WorkflowDependencies
from app.graph.state import InvestigationState, WorkflowMetadata, WorkflowStatus
from app.graph.workflow import build_workflow
from app.schemas.category import ClaimCategory
from app.utils.time import utc_now_iso

logger = get_logger(__name__)


async def run_investigation(
    claim: str,
    *,
    investigation_id: str | None = None,
    dependencies: WorkflowDependencies | None = None,
    max_follow_up_rounds: int = 1,
    node_max_retries: int = 1,
    retry_base_delay_seconds: float = 0.05,
    category_result: ClaimCategory | None = None,
) -> InvestigationState:
    """Execute the full multi-agent LangGraph investigation for a submitted claim.

    Args:
        claim: Raw claim text submitted for verification.
        investigation_id: Optional caller-supplied identifier (UUID generated otherwise).
        dependencies: Optional injected agents/services (defaults to live Phase 2/3 stack).
        max_follow_up_rounds: Maximum targeted follow-up rounds (hard-capped at ``1``).
        node_max_retries: Retry attempts permitted per failing node.
        retry_base_delay_seconds: Initial exponential-backoff delay between node retries.

    Returns:
        Validated ``InvestigationState`` containing evidence, arguments, analyst report,
        judge verdict, structured logs, errors, and timing metadata.
    """
    inv_id = investigation_id or str(uuid.uuid4())
    safe_follow_up_cap = max(0, min(max_follow_up_rounds, 1))

    initial_state = InvestigationState(
        investigation_id=inv_id,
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

    logger.info(
        "investigation_started",
        investigation_id=inv_id,
        claim_length=len(claim),
    )

    compiled_graph = build_workflow(dependencies=dependencies)
    final_raw = await compiled_graph.ainvoke(initial_state)
    final_state = (
        final_raw
        if isinstance(final_raw, InvestigationState)
        else InvestigationState.model_validate(final_raw)
    )

    logger.info(
        "investigation_finished",
        investigation_id=final_state.investigation_id,
        status=final_state.status.value,
        verdict=final_state.judge_result.verdict.value if final_state.judge_result else None,
        duration_ms=final_state.metadata.duration_ms,
        error_count=len(final_state.errors),
    )
    return final_state
