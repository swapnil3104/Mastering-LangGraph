"""Sequential static edges connecting three nodes.

Uses an `operator.add` reducer on `trace` so each node can append its marker
without overwriting markers recorded by upstream nodes.
"""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class TraceState(TypedDict):
    """State holding an ordered execution trace accumulated via list addition."""

    trace: Annotated[list[str], operator.add]


def first(state: TraceState) -> dict[str, list[str]]:
    """Record execution of the first node."""
    return {"trace": ["first"]}


def second(state: TraceState) -> dict[str, list[str]]:
    """Record execution of the second node."""
    return {"trace": ["second"]}


def third(state: TraceState) -> dict[str, list[str]]:
    """Record execution of the third node."""
    return {"trace": ["third"]}


def build_graph() -> CompiledStateGraph:
    """Wire three nodes into a strict sequential chain and compile."""
    builder = StateGraph(TraceState)
    builder.add_node("first", first)
    builder.add_node("second", second)
    builder.add_node("third", third)

    # Each static edge compiles to an EphemeralValue trigger channel.
    builder.add_edge(START, "first")
    builder.add_edge("first", "second")
    builder.add_edge("second", "third")
    builder.add_edge("third", END)
    return builder.compile()


def main() -> None:
    """Execute the sequential graph and print the accumulated trace."""
    app = build_graph()
    print(app.invoke({"trace": []}))


if __name__ == "__main__":
    main()
