"""LangGraph conditional edge routing functions."""

from __future__ import annotations

from typing import Literal

from app.graph.conditions import is_workflow_failed, should_run_followup_research
from app.graph.state import InvestigationState

NODE_CLASSIFY_CLAIM = "classify_claim"
NODE_PARALLEL_RESEARCH = "parallel_research"
NODE_TARGETED_RESEARCH = "targeted_research"
NODE_JUDGE = "judge"
NODE_COMPLETE = "complete_investigation"


def route_after_normalize(
    state: InvestigationState,
) -> Literal["classify_claim", "complete_investigation"]:
    """Route to claim classification if normalization succeeded, else finalize failure."""
    if is_workflow_failed(state) or not state.normalized_claim.strip():
        return NODE_COMPLETE
    return NODE_CLASSIFY_CLAIM


def route_after_analyst(
    state: InvestigationState,
) -> Literal["targeted_research", "judge"]:
    """Route to at most one targeted research round when requested by the Analyst."""
    if should_run_followup_research(state):
        return NODE_TARGETED_RESEARCH
    return NODE_JUDGE
