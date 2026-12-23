"""Diamond fan-out / fan-in graph topology with reducer-safe merging.

Demonstrates how a single ``prepare`` node fans out to two parallel branches
(``count_chars`` and ``count_words``) inside the same Pregel super-step, and
how a barrier edge synchronizes both branches into ``assemble_report``.
"""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class AnalysisState(TypedDict):
    """State schema for parallel text analysis.

    ``metrics`` uses ``operator.add`` as a reducer so concurrent list updates
    from ``count_chars`` and ``count_words`` are concatenated instead of
    raising ``InvalidUpdateError``.
    """

    text: str
    metrics: Annotated[list[str], operator.add]
    report: str


def prepare(state: AnalysisState) -> dict[str, str]:
    """Normalize input text before fanning out to parallel analyzers."""
    return {"text": state["text"].strip()}


def count_chars(state: AnalysisState) -> dict[str, list[str]]:
    """Compute character count and emit a single-item metric update."""
    return {"metrics": [f"chars={len(state['text'])}"]}


def count_words(state: AnalysisState) -> dict[str, list[str]]:
    """Compute word count and emit a single-item metric update."""
    return {"metrics": [f"words={len(state['text'].split())}"]}


def assemble_report(state: AnalysisState) -> dict[str, str]:
    """Join all parallel metrics into a deterministic summary report.

    Sorting guarantees deterministic output regardless of which parallel branch
    finishes first at runtime.
    """
    joined = ", ".join(sorted(state["metrics"]))
    return {"report": f"Report -> {joined}"}


def build_diamond_graph() -> CompiledStateGraph:
    """Build and compile the diamond fan-out / fan-in analysis graph."""
    builder = StateGraph(AnalysisState)

    builder.add_node("prepare", prepare)
    builder.add_node("count_chars", count_chars)
    builder.add_node("count_words", count_words)
    builder.add_node("assemble_report", assemble_report)

    # Entry edge into the normalization stage.
    builder.add_edge(START, "prepare")

    # Fan-out: both outgoing edges activate in the next super-step in parallel.
    builder.add_edge("prepare", "count_chars")
    builder.add_edge("prepare", "count_words")

    # Barrier fan-in: assemble_report runs only after BOTH branches finish.
    builder.add_edge(["count_chars", "count_words"], "assemble_report")

    # Exit edge terminates the workflow.
    builder.add_edge("assemble_report", END)
    return builder.compile()


if __name__ == "__main__":
    app = build_diamond_graph()
    result = app.invoke(
        {"text": "  Build clean diamond graphs  ", "metrics": [], "report": ""}
    )
    print(result["report"])  # Expected (illustrative): Report -> chars=26, words=4
