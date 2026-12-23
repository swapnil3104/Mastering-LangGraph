"""Subgraphs in LangGraph (v1.0+, offline, zero API keys).

Demonstrates BOTH canonical subgraph integration patterns:
1. Shared-state subgraph (``parent.add_node("normalize_sub", normalize_graph)``):
   parent and child share the ``text`` key; LangGraph merges it automatically.
2. Transformed-state / isolated subgraph (invoked inside ``score_adapter``):
   child keeps private scratchpad fields (``tokens``, ``raw_points``) completely
   hidden from ``ParentState``.
3. Hierarchical observation via ``stream(..., stream_mode="updates", subgraphs=True)``.
"""

from __future__ import annotations

import operator
import re
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph


# ---------------------------------------------------------------------------
# Subgraph 1: Shared-state subgraph (overlaps on `text` only)
# Notice we intentionally do NOT share `trace` with the child to avoid the
# reducer double-append trap when a parent list flows into and out of a child.
# ---------------------------------------------------------------------------
class NormalizeState(TypedDict):
    text: str


def strip_whitespace(state: NormalizeState) -> dict[str, str]:
    return {"text": " ".join(state["text"].strip().split())}


def lowercase_text(state: NormalizeState) -> dict[str, str]:
    return {"text": state["text"].lower()}


def build_normalize_subgraph():
    sub = StateGraph(NormalizeState)
    sub.add_node("strip_whitespace", strip_whitespace)
    sub.add_node("lowercase_text", lowercase_text)
    sub.add_edge(START, "strip_whitespace")
    sub.add_edge("strip_whitespace", "lowercase_text")
    sub.add_edge("lowercase_text", END)
    return sub.compile()


# ---------------------------------------------------------------------------
# Subgraph 2: Transformed-state (isolated) subgraph with private scratchpad
# ---------------------------------------------------------------------------
class QualityChildState(TypedDict):
    content: str
    tokens: list[str]
    raw_points: int
    score: int
    grade: str


def tokenize(state: QualityChildState) -> dict[str, object]:
    tokens = re.findall(r"[a-z0-9]+", state["content"])
    return {"tokens": tokens}


def compute_score(state: QualityChildState) -> dict[str, int]:
    unique_count = len(set(state["tokens"]))
    raw_points = min(100, unique_count * 12 + (10 if len(state["tokens"]) >= 6 else 0))
    return {"raw_points": raw_points, "score": raw_points}


def assign_grade(state: QualityChildState) -> dict[str, str]:
    score = state["score"]
    grade = "A" if score >= 85 else ("B" if score >= 65 else "C")
    return {"grade": grade}


def build_quality_subgraph():
    sub = StateGraph(QualityChildState)
    sub.add_node("tokenize", tokenize)
    sub.add_node("compute_score", compute_score)
    sub.add_node("assign_grade", assign_grade)
    sub.add_edge(START, "tokenize")
    sub.add_edge("tokenize", "compute_score")
    sub.add_edge("compute_score", "assign_grade")
    sub.add_edge("assign_grade", END)
    return sub.compile()


# ---------------------------------------------------------------------------
# Parent orchestrator graph combining both subgraphs
# ---------------------------------------------------------------------------
class ParentState(TypedDict):
    text: str
    score: int
    grade: str
    trace: Annotated[list[str], operator.add]


def prepare_parent(state: ParentState) -> dict[str, object]:
    return {"trace": ["prepare_parent"]}


def make_score_adapter(quality_subgraph):
    """Wrap the private-schema subgraph behind an explicit schema translation node."""

    def score_adapter(state: ParentState) -> dict[str, object]:
        child_input: QualityChildState = {
            "content": state["text"],
            "tokens": [],
            "raw_points": 0,
            "score": 0,
            "grade": "",
        }
        child_output = quality_subgraph.invoke(child_input)
        return {
            "score": child_output["score"],
            "grade": child_output["grade"],
            "trace": ["score_adapter"],
        }

    return score_adapter


def finalize_parent(state: ParentState) -> dict[str, object]:
    return {"trace": ["finalize_parent"]}


def build_parent_graph():
    normalize_subgraph = build_normalize_subgraph()
    quality_subgraph = build_quality_subgraph()

    parent = StateGraph(ParentState)
    parent.add_node("prepare_parent", prepare_parent)
    # Pattern 1: Shared-state subgraph added directly as a node.
    parent.add_node("normalize_sub", normalize_subgraph)
    # Pattern 2: Isolated subgraph called inside a schema-translating node.
    parent.add_node("score_adapter", make_score_adapter(quality_subgraph))
    parent.add_node("finalize_parent", finalize_parent)

    parent.add_edge(START, "prepare_parent")
    parent.add_edge("prepare_parent", "normalize_sub")
    parent.add_edge("normalize_sub", "score_adapter")
    parent.add_edge("score_adapter", "finalize_parent")
    parent.add_edge("finalize_parent", END)
    return parent.compile()


if __name__ == "__main__":
    parent_graph = build_parent_graph()

    payload: ParentState = {
        "text": "  LangGraph   Subgraphs  Keep Complex   Workflows Modular And Clean  ",
        "score": 0,
        "grade": "",
        "trace": [],
    }

    result = parent_graph.invoke(payload)

    print("=== Subgraphs Orchestration Result ===")
    print(f"Normalized text : {result['text']!r}")
    print(f"Score / Grade   : {result['score']} / {result['grade']}")
    print(f"Parent keys     : {sorted(result.keys())}")

    print("\n=== Subgraph Streaming (subgraphs=True) ===")
    seen_child_ns = False
    for namespace, update in parent_graph.stream(payload, stream_mode="updates", subgraphs=True):
        if namespace:
            seen_child_ns = True
        print(f"  ns={str(namespace):40s} -> {list(update.keys())}")

    # Verify shared-state subgraph transformed `text`.
    assert result["text"] == "langgraph subgraphs keep complex workflows modular and clean"
    # Verify transformed-state subgraph computed score/grade without leaking private keys.
    assert result["score"] == 100
    assert result["grade"] == "A"
    assert "tokens" not in result
    assert "raw_points" not in result
    assert "content" not in result
    # Verify parent trace has no duplicates.
    assert result["trace"] == ["prepare_parent", "score_adapter", "finalize_parent"]
    assert seen_child_ns
    print("\nAll assertions passed.")
