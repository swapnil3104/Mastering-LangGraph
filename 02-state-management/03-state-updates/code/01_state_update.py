"""Demonstrating default overwrite state updates across sequential nodes.

Without a reducer attached via `typing.Annotated`, every key uses LangGraph's
default `LastValue` channel: returning a new value for a key replaces its
previous value at the end of that super-step.
"""

from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class DraftState(TypedDict):
    """State tracking an iteratively revised document draft."""

    topic: str
    draft: str
    version: int


def write_v1(state: DraftState) -> dict[str, Any]:
    """Create the initial draft and set version to 1 (overwrites empty values)."""
    return {"draft": f"Initial draft about {state['topic']}.", "version": 1}


def revise_v2(state: DraftState) -> dict[str, Any]:
    """Read the latest `draft` and `version`, then overwrite both keys."""
    return {
        "draft": f"{state['draft']} Added concrete examples.",
        "version": state["version"] + 1,
    }


def build_graph() -> CompiledStateGraph[Any, Any, Any, Any]:
    """Construct and compile the two-step drafting graph."""
    builder = StateGraph(DraftState)
    builder.add_node("write_v1", write_v1)
    builder.add_node("revise_v2", revise_v2)
    builder.add_edge(START, "write_v1")
    builder.add_edge("write_v1", "revise_v2")
    builder.add_edge("revise_v2", END)
    return builder.compile()


if __name__ == "__main__":
    app = build_graph()
    print(app.invoke({"topic": "State Updates", "draft": "", "version": 0}))
