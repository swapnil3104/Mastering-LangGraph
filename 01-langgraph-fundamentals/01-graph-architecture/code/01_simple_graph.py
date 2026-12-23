"""Simple 3-node StateGraph demonstrating core LangGraph architecture.

Models a linear text-processing pipeline where each node reads the frozen
state snapshot for its Pregel super-step and returns a partial dict update
targeting only the state channel it owns.
"""

from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class PipelineState(TypedDict):
    """Shared state schema; each unannotated key compiles to a LastValue channel."""

    text: str
    word_count: int
    result: str


def normalize(state: PipelineState) -> dict[str, str]:
    """Trim leading/trailing whitespace and update only the `text` channel."""
    return {"text": state["text"].strip()}


def count_words(state: PipelineState) -> dict[str, int]:
    """Count whitespace-delimited tokens from the normalized `text` channel."""
    return {"word_count": len(state["text"].split())}


def summarize(state: PipelineState) -> dict[str, str]:
    """Format a human-readable summary using upstream `text` and `word_count`."""
    return {"result": f"'{state['text']}' ({state['word_count']} words)"}


def build_graph() -> CompiledStateGraph:
    """Declare nodes and static edges, then compile into an immutable runtime."""
    builder = StateGraph(PipelineState)

    # Register computation vertices with explicit, trace-friendly names.
    builder.add_node("normalize", normalize)
    builder.add_node("count_words", count_words)
    builder.add_node("summarize", summarize)

    # Wire explicit START/END boundaries and sequential transitions.
    builder.add_edge(START, "normalize")
    builder.add_edge("normalize", "count_words")
    builder.add_edge("count_words", "summarize")
    builder.add_edge("summarize", END)

    # compile() validates topology and builds the underlying Pregel network.
    return builder.compile()


def main() -> None:
    """Build and invoke the pipeline once with illustrative input."""
    app = build_graph()
    initial_state: PipelineState = {
        "text": "  LangGraph models stateful workflows  ",
        "word_count": 0,
        "result": "",
    }
    output: dict[str, Any] = app.invoke(initial_state)
    print(output)


if __name__ == "__main__":
    main()
