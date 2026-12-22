"""Pure predicate functions governing LangGraph conditional routing."""

from __future__ import annotations

from app.graph.state import InvestigationState, WorkflowStatus


def is_workflow_failed(state: InvestigationState) -> bool:
    """Return True if the workflow reached an unrecoverable failure state."""
    return state.status == WorkflowStatus.FAILED


def has_normalized_claim(state: InvestigationState) -> bool:
    """Return True if claim normalization succeeded with non-empty text."""
    return bool(state.normalized_claim and state.normalized_claim.strip())


def has_followup_queries(state: InvestigationState) -> bool:
    """Return True if the Critical Analyst proposed targeted follow-up queries."""
    report = state.analyst_report
    if report is None:
        return False
    return any(query.strip() for query in report.followup_queries)


def should_run_followup_research(state: InvestigationState) -> bool:
    """Determine whether one additional targeted research round should run.

    Strict loop guard:
        - Requires ``state.follow_up_required`` (mirrored from Analyst report).
        - Requires ``state.follow_up_count < state.metadata.follow_up_max_rounds``
          (default cap is ``1``—prevents infinite loops).
        - Requires non-empty follow-up queries from the Critical Analyst.
        - Never runs after a fatal workflow failure.
    """
    if is_workflow_failed(state):
        return False
    if not state.follow_up_required:
        return False
    max_rounds = min(state.metadata.follow_up_max_rounds, 1)
    if state.follow_up_count >= max_rounds:
        return False
    return has_followup_queries(state)
