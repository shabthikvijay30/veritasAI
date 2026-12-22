"""LangGraph StateGraph builder for the VeritasAI fact-checking workflow.

Graph topology:
    START
      ↓
    normalize_claim
      ├── (on failure) ───────────────► complete_investigation → END
      ↓
    classify_claim
      ↓
    parallel_research (PRO || CON)
      ↓
    merge_evidence
      ↓
    critical_analyst
      ├── (follow-up needed & < 1) ───► targeted_research ─┐
      │                                                     └─► critical_analyst
      └── (otherwise) ────────────────► judge → complete_investigation → END
"""

from __future__ import annotations

from typing import Any

from langgraph.graph import END, START, StateGraph

from app.graph.nodes import WorkflowDependencies, WorkflowNodes
from app.graph.router import (
    NODE_CLASSIFY_CLAIM,
    NODE_COMPLETE,
    NODE_JUDGE,
    NODE_PARALLEL_RESEARCH,
    NODE_TARGETED_RESEARCH,
    route_after_analyst,
    route_after_normalize,
)
from app.graph.state import InvestigationState


def build_workflow(dependencies: WorkflowDependencies | None = None) -> Any:
    """Build and compile the VeritasAI LangGraph ``StateGraph``."""
    deps = dependencies or WorkflowDependencies.create_default()
    nodes = WorkflowNodes(deps)

    graph = StateGraph(InvestigationState)

    graph.add_node("normalize_claim", nodes.normalize_claim)
    graph.add_node(NODE_CLASSIFY_CLAIM, nodes.classify_claim)
    graph.add_node(NODE_PARALLEL_RESEARCH, nodes.parallel_research)
    graph.add_node("merge_evidence", nodes.merge_evidence)
    graph.add_node("critical_analyst", nodes.critical_analyst)
    graph.add_node(NODE_TARGETED_RESEARCH, nodes.targeted_research)
    graph.add_node(NODE_JUDGE, nodes.judge)
    graph.add_node(NODE_COMPLETE, nodes.complete_investigation)

    graph.add_edge(START, "normalize_claim")
    graph.add_conditional_edges(
        "normalize_claim",
        route_after_normalize,
        {
            NODE_CLASSIFY_CLAIM: NODE_CLASSIFY_CLAIM,
            NODE_COMPLETE: NODE_COMPLETE,
        },
    )
    graph.add_edge(NODE_CLASSIFY_CLAIM, NODE_PARALLEL_RESEARCH)
    graph.add_edge(NODE_PARALLEL_RESEARCH, "merge_evidence")
    graph.add_edge("merge_evidence", "critical_analyst")
    graph.add_conditional_edges(
        "critical_analyst",
        route_after_analyst,
        {
            NODE_TARGETED_RESEARCH: NODE_TARGETED_RESEARCH,
            NODE_JUDGE: NODE_JUDGE,
        },
    )
    graph.add_edge(NODE_TARGETED_RESEARCH, "critical_analyst")
    graph.add_edge(NODE_JUDGE, NODE_COMPLETE)
    graph.add_edge(NODE_COMPLETE, END)

    return graph.compile()
