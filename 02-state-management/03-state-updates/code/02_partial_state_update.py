"""Partial state updates: each node returns only the single key it owns.

Returning minimal deltas instead of copying `{**state, ...}` prevents
accidental overwrites during parallel execution, keeps stream event payloads
compact, and establishes clear single-writer ownership per state key.
"""

from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class ReportState(TypedDict):
    """State representing a scored review report."""

    title: str
    raw_score: int
    grade: str
    approved: bool


def assign_grade(state: ReportState) -> dict[str, Any]:
    """Map numeric `raw_score` to a letter grade."""
    score = state["raw_score"]
    grade = "A" if score >= 90 else "B" if score >= 75 else "C"
    # Only updates `grade`; `title`, `raw_score`, and `approved` remain untouched.
    return {"grade": grade}


def evaluate_approval(state: ReportState) -> dict[str, Any]:
    """Determine approval strictly from the grade assigned upstream."""
    # Only updates `approved`; all other channels preserve their prior values.
    return {"approved": state["grade"] in {"A", "B"}}


def build_graph() -> CompiledStateGraph[Any, Any, Any, Any]:
    """Construct and compile the report-grading graph."""
    builder = StateGraph(ReportState)
    builder.add_node("assign_grade", assign_grade)
    builder.add_node("evaluate_approval", evaluate_approval)
    builder.add_edge(START, "assign_grade")
    builder.add_edge("assign_grade", "evaluate_approval")
    builder.add_edge("evaluate_approval", END)
    return builder.compile()


if __name__ == "__main__":
    app = build_graph()
    for score in (94, 68):
        out = app.invoke(
            {"title": "Q4 Review", "raw_score": score, "grade": "", "approved": False}
        )
        print(out)
