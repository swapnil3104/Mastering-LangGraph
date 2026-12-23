"""Offline demonstration of advanced state patterns in LangGraph (>=1.0.0).

Covers:
1. Strict public API contract via input_schema and output_schema on StateGraph.
2. Internal PrivateState channels invisible to callers yet visible in checkpoints.
3. Embedding a reusable subgraph with a completely disjoint schema via an adapter node.
4. Clearing internal reducer-backed scratchpads cleanly with Overwrite([]).

Requires langgraph>=1.0.0. No API keys or network access required.
"""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Overwrite


# --- Public API Contract Schemas ---
class PublicInput(TypedDict):
    """Minimal caller input schema."""

    question: str


class PublicOutput(TypedDict):
    """Minimal caller output schema (no internal scratch keys leak)."""

    answer: str
    confidence: float


# --- Private Internal State ---
class InternalOverall(PublicInput, PublicOutput):
    """Full working state combining public fields and private scratch channels."""

    normalized: str
    scratch_notes: Annotated[list[str], operator.add]


# --- Reusable Subgraph with Completely Disjoint Schema ---
class ScorerSubState(TypedDict):
    """Subgraph knows nothing about parent field names."""

    raw_text: str
    quality: float
    formatted: str


def sub_score(state: ScorerSubState) -> dict[str, float]:
    quality = 0.92 if "?" in state["raw_text"] else 0.70
    return {"quality": quality}


def sub_format(state: ScorerSubState) -> dict[str, str]:
    return {"formatted": f"Answer for: {state['raw_text'].upper()}"}


def build_disjoint_subgraph():
    """Compile an independent, reusable subgraph."""
    sub = StateGraph(ScorerSubState)
    sub.add_node("score", sub_score)
    sub.add_node("format", sub_format)
    sub.add_edge(START, "score")
    sub.add_edge("score", "format")
    sub.add_edge("format", END)
    return sub.compile()


def build_parent_graph():
    """Compile parent graph enforcing input_schema, output_schema, and subgraph mapping."""
    scorer_subgraph = build_disjoint_subgraph()

    def analyze_node(state: PublicInput) -> dict[str, object]:
        normalized = state["question"].strip().lower()
        return {
            "normalized": normalized,
            "scratch_notes": [f"normalized:{normalized}"],
        }

    def subgraph_adapter_node(state: InternalOverall) -> dict[str, object]:
        # Translate parent schema -> disjoint subgraph schema -> parent update.
        sub_result = scorer_subgraph.invoke(
            {"raw_text": state["normalized"], "quality": 0.0, "formatted": ""}
        )
        return {
            "answer": sub_result["formatted"],
            "confidence": sub_result["quality"],
            "scratch_notes": [f"scored:{sub_result['quality']}"],
        }

    def finalize_node(state: InternalOverall) -> dict[str, object]:
        # Confirm scratch notes existed internally, then clear them via Overwrite.
        assert len(state["scratch_notes"]) == 2
        return {"scratch_notes": Overwrite([])}

    builder = StateGraph(
        InternalOverall,
        input_schema=PublicInput,
        output_schema=PublicOutput,
    )
    builder.add_node("analyze", analyze_node)
    builder.add_node("score_adapter", subgraph_adapter_node)
    builder.add_node("finalize", finalize_node)

    builder.add_edge(START, "analyze")
    builder.add_edge("analyze", "score_adapter")
    builder.add_edge("score_adapter", "finalize")
    builder.add_edge("finalize", END)
    return builder.compile(checkpointer=InMemorySaver())


def main() -> None:
    """Verify schema projection, disjoint subgraph adaptation, and Overwrite reset."""
    print("=== Advanced State Patterns Demo ===")
    graph = build_parent_graph()
    config = {"configurable": {"thread_id": "state-patterns-1"}}

    # Caller supplies ONLY PublicInput keys.
    output = graph.invoke({"question": "  What is Pregel?  "}, config=config)
    print(f"Output keys (strictly OutputState): {sorted(output.keys())}")
    print(f"Output payload: {output}")

    # Output MUST match PublicOutput exactly — no internal scratch keys leak.
    assert set(output.keys()) == {"answer", "confidence"}
    assert output["answer"] == "Answer for: WHAT IS PREGEL?"
    assert output["confidence"] == 0.92

    # Checkpoints still retain internal state for debugging, with scratch cleared by Overwrite.
    snap = graph.get_state(config)
    print(
        f"Checkpoint internal normalized={snap.values['normalized']!r} | "
        f"scratch_notes={snap.values['scratch_notes']} (cleared via Overwrite)"
    )
    assert snap.values["normalized"] == "what is pregel?"
    assert snap.values["scratch_notes"] == []

    print("All advanced state pattern assertions passed.")


if __name__ == "__main__":
    main()
