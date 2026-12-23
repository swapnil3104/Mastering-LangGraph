"""Fan-out and fan-in using multiple static edges (requires a reducer).

`search_docs` and `search_code` execute concurrently in the same Pregel
super-step. Because both write to `results`, the `operator.add` reducer is
mandatory to prevent `InvalidUpdateError`.
"""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class FanOutState(TypedDict):
    """Shared state where concurrent branches append into `results`."""

    query: str
    # BinaryOperatorAggregate channel: merges parallel list writes cleanly.
    results: Annotated[list[str], operator.add]


def plan(state: FanOutState) -> dict[str, list[str]]:
    """Emit an initial planning entry before fanning out."""
    return {"results": [f"planned:{state['query']}"]}


def search_docs(state: FanOutState) -> dict[str, list[str]]:
    """Simulated documentation search branch (runs concurrently with search_code)."""
    return {"results": ["docs_hit"]}


def search_code(state: FanOutState) -> dict[str, list[str]]:
    """Simulated code search branch (runs concurrently with search_docs)."""
    return {"results": ["code_hit"]}


def merge(state: FanOutState) -> dict[str, list[str]]:
    """Run once after both parallel search branches finish."""
    return {"results": [f"merged({len(state['results'])} items)"]}


def build_graph() -> CompiledStateGraph:
    """Build a fan-out / barrier fan-in topology and compile."""
    builder = StateGraph(FanOutState)
    builder.add_node("plan", plan)
    builder.add_node("search_docs", search_docs)
    builder.add_node("search_code", search_code)
    builder.add_node("merge", merge)

    builder.add_edge(START, "plan")

    # Fan-out: multiple outgoing edges schedule targets in the same super-step.
    builder.add_edge("plan", "search_docs")
    builder.add_edge("plan", "search_code")

    # Barrier fan-in: compiles to a NamedBarrierValue waiting for ALL listed nodes.
    builder.add_edge(["search_docs", "search_code"], "merge")
    builder.add_edge("merge", END)
    return builder.compile()


def main() -> None:
    """Invoke the fan-out/fan-in graph and print the merged state."""
    app = build_graph()
    print(app.invoke({"query": "langgraph edges", "results": []}))


if __name__ == "__main__":
    main()
