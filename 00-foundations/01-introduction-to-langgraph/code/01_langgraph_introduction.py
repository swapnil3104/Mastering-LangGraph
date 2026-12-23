"""Minimal introduction to LangGraph (offline, no API key required).

Demonstrates the three core building blocks of a LangGraph v1.0 workflow:
1. State: a shared ``TypedDict`` schema passed between nodes.
2. Nodes: pure-style Python functions returning partial state updates.
3. Edges: directed transitions connecting ``START``, nodes, and ``END``.

Run from the repository root:
    python 00-foundations/01-introduction-to-langgraph/code/01_langgraph_introduction.py
"""

from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph


class IntroState(TypedDict):
    """Shared state schema flowing through the introduction graph.

    Attributes:
        topic: Subject name supplied by the caller.
        summary: Incrementally constructed description of the topic.
        steps: Counter tracking how many nodes have executed.
    """

    topic: str
    summary: str
    steps: int


def define_problem(state: IntroState) -> dict[str, Any]:
    """First node: frame why stateful graph orchestration matters.

    Returns only the keys modified by this node (partial state update).
    """
    topic = state.get("topic", "LangGraph").strip() or "LangGraph"
    current_steps = state.get("steps", 0)
    return {
        "summary": f"{topic} models AI workflows as stateful graphs.",
        "steps": current_steps + 1,
    }


def highlight_capability(state: IntroState) -> dict[str, Any]:
    """Second node: append core LangGraph capabilities to the summary.

    Reads the state produced by the previous super-step and emits an update
    for ``summary`` and ``steps`` without mutating ``state`` in place.
    """
    current_summary = state.get("summary", "")
    current_steps = state.get("steps", 0)
    return {
        "summary": f"{current_summary} Supports cycles, memory, and HITL.",
        "steps": current_steps + 1,
    }


def build_graph() -> Any:
    """Build and compile the two-node introduction ``StateGraph``.

    Returns:
        A compiled LangGraph runnable supporting ``invoke``, ``stream``,
        and graph inspection via ``get_graph()``.
    """
    builder = StateGraph(IntroState)

    # Register node callables with unique string identifiers.
    builder.add_node("define_problem", define_problem)
    builder.add_node("highlight_capability", highlight_capability)

    # Define deterministic execution flow: START -> define_problem -> highlight_capability -> END.
    builder.add_edge(START, "define_problem")
    builder.add_edge("define_problem", "highlight_capability")
    builder.add_edge("highlight_capability", END)

    return builder.compile()


def main() -> int:
    """Execute the introduction graph and print the final state."""
    try:
        app = build_graph()
        initial_state: IntroState = {
            "topic": "LangGraph",
            "summary": "",
            "steps": 0,
        }
        result = app.invoke(initial_state)
        print("Final state:", result)
        return 0
    except Exception as exc:  # pragma: no cover - defensive CLI error handling
        print(f"Error running introduction graph: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
