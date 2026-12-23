"""Export a compiled LangGraph topology to Mermaid and ASCII.

Demonstrates how to obtain a drawable graph representation from a compiled
``CompiledStateGraph`` using ``get_graph(xray=True)`` and render it as portable
Mermaid syntax (offline) or terminal ASCII art (requires ``grandalf``).
"""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class WorkflowState(TypedDict):
    """State capturing visited node labels across parallel branches."""

    notes: Annotated[list[str], operator.add]


def intake(state: WorkflowState) -> dict[str, list[str]]:
    """Record entry into the workflow."""
    return {"notes": ["intake"]}


def branch_a(state: WorkflowState) -> dict[str, list[str]]:
    """Execute parallel branch A."""
    return {"notes": ["a"]}


def branch_b(state: WorkflowState) -> dict[str, list[str]]:
    """Execute parallel branch B."""
    return {"notes": ["b"]}


def merge(state: WorkflowState) -> dict[str, list[str]]:
    """Synchronize parallel branches and record completion."""
    return {"notes": ["merge"]}


def build_graph() -> CompiledStateGraph:
    """Build and compile the sample diamond workflow for inspection."""
    builder = StateGraph(WorkflowState)
    builder.add_node("intake", intake)
    builder.add_node("branch_a", branch_a)
    builder.add_node("branch_b", branch_b)
    builder.add_node("merge", merge)

    builder.add_edge(START, "intake")
    builder.add_edge("intake", "branch_a")
    builder.add_edge("intake", "branch_b")
    builder.add_edge(["branch_a", "branch_b"], "merge")
    builder.add_edge("merge", END)
    return builder.compile()


if __name__ == "__main__":
    app = build_graph()
    # xray=True expands nested subgraphs when inspecting composed workflows.
    drawable_graph = app.get_graph(xray=True)

    print("=== Mermaid Flowchart ===")
    print(drawable_graph.draw_mermaid())

    print("\n=== ASCII Diagram ===")
    try:
        print(drawable_graph.draw_ascii())
    except ImportError:
        print("Tip: install `grandalf` to enable ASCII graph printing.")
