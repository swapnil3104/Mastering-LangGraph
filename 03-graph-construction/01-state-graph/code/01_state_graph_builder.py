"""Building and compiling a StateGraph using fluent method chaining.

Demonstrates the canonical LangGraph >= 1.0.0 Graph API pattern:
1. Define a typed state schema with ``TypedDict``.
2. Write pure node functions that accept state and return partial state updates.
3. Register nodes and edges on a mutable ``StateGraph`` builder via chaining.
4. Freeze and validate the topology into an executable ``CompiledStateGraph``.
"""

from __future__ import annotations

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class BuilderState(TypedDict):
    """Shared state passed through the sequential arithmetic pipeline."""

    value: int


def add_five(state: BuilderState) -> dict[str, int]:
    """Increment the current state value by 5.

    Returning only the modified key keeps node updates minimal and composable
    when graphs grow to many state channels.
    """
    return {"value": state["value"] + 5}


def multiply_three(state: BuilderState) -> dict[str, int]:
    """Multiply the current state value by 3."""
    return {"value": state["value"] * 3}


def build_graph() -> CompiledStateGraph:
    """Construct and compile the linear ``add_five -> multiply_three`` graph.

    Fluent chaining is concise and readable for small, linear pipelines.
    For larger graphs with conditional branches or loops, prefer storing
    ``builder = StateGraph(BuilderState)`` and configuring one statement per line.
    """
    return (
        StateGraph(BuilderState)
        .add_node("add_five", add_five)
        .add_node("multiply_three", multiply_three)
        .add_edge(START, "add_five")
        .add_edge("add_five", "multiply_three")
        .add_edge("multiply_three", END)
        # .compile() validates reachability, edge targets, and schema wiring.
        .compile()
    )


if __name__ == "__main__":
    app = build_graph()
    # Execution trace: 2 -> add_five (7) -> multiply_three (21) -> END
    result = app.invoke({"value": 2})
    print(result)  # Expected (illustrative): {'value': 21}
