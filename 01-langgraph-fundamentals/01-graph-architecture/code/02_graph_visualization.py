"""Visualize a compiled LangGraph topology as Mermaid and ASCII.

Demonstrates calling `app.get_graph()` on a CompiledStateGraph without
executing any nodes—useful for design reviews, docs, and CI checks.
"""

from __future__ import annotations

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class VizState(TypedDict):
    """Minimal state tracking a trace string through two nodes."""

    value: str


def step_a(state: VizState) -> dict[str, str]:
    """Append marker `A` to the incoming value."""
    return {"value": f"{state['value']} -> A"}


def step_b(state: VizState) -> dict[str, str]:
    """Append marker `B` to the value produced by `step_a`."""
    return {"value": f"{state['value']} -> B"}


def build_graph() -> CompiledStateGraph:
    """Build and compile a two-step graph for topology inspection."""
    builder = StateGraph(VizState)
    builder.add_node("step_a", step_a)
    builder.add_node("step_b", step_b)

    builder.add_edge(START, "step_a")
    builder.add_edge("step_a", "step_b")
    builder.add_edge("step_b", END)
    return builder.compile()


def main() -> None:
    """Render Mermaid syntax and (when grandalf is installed) ASCII art."""
    app = build_graph()
    # `get_graph()` returns a DrawableGraph describing nodes and edges.
    graph_view = app.get_graph()

    print("=== Mermaid Syntax ===")
    print(graph_view.draw_mermaid())

    print("\n=== ASCII Diagram (requires grandalf) ===")
    try:
        print(graph_view.draw_ascii())
    except ImportError:
        # `grandalf` is an optional dependency used only for ASCII layout.
        print("Install grandalf (`pip install grandalf`) to enable ASCII rendering.")


if __name__ == "__main__":
    main()
