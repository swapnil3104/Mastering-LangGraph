"""Separating public input/output schemas from internal working state.

Uses the current LangGraph >=1.0.0 keyword arguments `input_schema` and
`output_schema` (superseding the deprecated `input` / `output` arguments) so
internal scratchpad keys never leak into the graph's public return value.
"""

from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class InputState(TypedDict):
    """Public input contract accepted by `.invoke()`."""

    question: str


class OutputState(TypedDict):
    """Public output contract returned by `.invoke()`."""

    answer: str


class OverallState(InputState, OutputState):
    """Full internal state combining public fields and private scratchpad keys."""

    internal_notes: str
    confidence: float


def think(state: InputState) -> dict[str, Any]:
    """Read only the public input and populate private internal fields."""
    return {
        "internal_notes": f"Analyzed question ({len(state['question'])} chars)",
        "confidence": 0.92,
    }


def respond(state: OverallState) -> dict[str, Any]:
    """Read internal working state and produce the public answer field."""
    return {
        "answer": f"Answer to '{state['question']}' (confidence={state['confidence']:.2f})."
    }


def build_graph() -> CompiledStateGraph[Any, Any, Any, Any]:
    """Construct and compile a graph with distinct input, overall, and output schemas."""
    builder = StateGraph(
        OverallState,
        input_schema=InputState,
        output_schema=OutputState,
    )
    builder.add_node("think", think)
    builder.add_node("respond", respond)
    builder.add_edge(START, "think")
    builder.add_edge("think", "respond")
    builder.add_edge("respond", END)
    return builder.compile()


if __name__ == "__main__":
    app = build_graph()
    result = app.invoke({"question": "Why separate input and output schemas?"})
    # Notice `internal_notes` and `confidence` are filtered out of the public output.
    print(result)
