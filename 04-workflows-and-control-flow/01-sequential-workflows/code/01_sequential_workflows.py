"""Sequential Workflows in LangGraph (v1.0+, offline, zero API keys).

Demonstrates:
1. Linear DAG execution with ``StateGraph``, ``START``, and ``END``.
2. Explicit ``add_edge`` chaining vs ``add_sequence`` shorthand.
3. Schema boundaries via ``input_schema`` and ``output_schema`` so internal
   scratchpad keys stay hidden from callers.
4. Observing superstep-by-superstep partial state updates via ``stream()``.
"""

from __future__ import annotations

import operator
import re
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph

STOPWORDS = frozenset({"the", "and", "for", "with", "that", "this", "from", "are", "was"})


class InputState(TypedDict):
    """Public input schema accepted by the compiled workflow."""

    raw_text: str


class OutputState(TypedDict):
    """Public output schema returned to callers after END."""

    word_count: int
    summary: str


class PipelineState(InputState, OutputState):
    """Full internal state schema holding private intermediate keys."""

    cleaned_text: str
    keywords: list[str]
    trace: Annotated[list[str], operator.add]


def normalize_text(state: PipelineState) -> dict[str, object]:
    """Collapse whitespace, lowercase text, and strip stray punctuation."""
    collapsed = " ".join(state["raw_text"].strip().lower().split())
    cleaned = re.sub(r"[^a-z0-9\s]", "", collapsed)
    return {
        "cleaned_text": cleaned,
        "trace": ["normalize_text"],
    }


def extract_metrics(state: PipelineState) -> dict[str, object]:
    """Compute word count and top deterministic content keywords."""
    tokens = state["cleaned_text"].split()
    keywords = sorted({tok for tok in tokens if len(tok) >= 4 and tok not in STOPWORDS})[:5]
    return {
        "word_count": len(tokens),
        "keywords": keywords,
        "trace": ["extract_metrics"],
    }


def build_summary(state: PipelineState) -> dict[str, object]:
    """Render a deterministic one-line summary from extracted metrics."""
    kw_text = ", ".join(state["keywords"]) if state["keywords"] else "none"
    summary = f"{state['word_count']} words | keywords: {kw_text}"
    return {
        "summary": summary,
        "trace": ["build_summary"],
    }


def build_graph_with_add_edge():
    """Build the linear pipeline using explicit add_edge calls."""
    builder = StateGraph(
        PipelineState,
        input_schema=InputState,
        output_schema=OutputState,
    )
    builder.add_node("normalize_text", normalize_text)
    builder.add_node("extract_metrics", extract_metrics)
    builder.add_node("build_summary", build_summary)

    # Explicit edges are easy to read when branches may be added later.
    builder.add_edge(START, "normalize_text")
    builder.add_edge("normalize_text", "extract_metrics")
    builder.add_edge("extract_metrics", "build_summary")
    builder.add_edge("build_summary", END)
    return builder.compile()


def build_graph_with_add_sequence():
    """Build the identical pipeline using LangGraph's add_sequence helper."""
    builder = StateGraph(
        PipelineState,
        input_schema=InputState,
        output_schema=OutputState,
    )
    # add_sequence registers nodes and chains consecutive pairs automatically.
    # You still wire START -> first node and last node -> END.
    builder.add_sequence([
        ("normalize_text", normalize_text),
        ("extract_metrics", extract_metrics),
        ("build_summary", build_summary),
    ])
    builder.add_edge(START, "normalize_text")
    builder.add_edge("build_summary", END)
    return builder.compile()


if __name__ == "__main__":
    sample_input: InputState = {
        "raw_text": "  LangGraph   builds stateful, deterministic sequential workflows!  "
    }

    edge_graph = build_graph_with_add_edge()
    seq_graph = build_graph_with_add_sequence()

    edge_result = edge_graph.invoke(sample_input)
    seq_result = seq_graph.invoke(sample_input)

    print("=== Sequential Workflow Output ===")
    print(seq_result)

    print("\n=== Superstep Stream (stream_mode='updates') ===")
    executed_steps: list[str] = []
    for update in seq_graph.stream(sample_input, stream_mode="updates"):
        for node_name, delta in update.items():
            executed_steps.append(node_name)
            print(f"  [{node_name}] -> {delta}")

    # Verify both wiring styles produce identical output.
    assert edge_result == seq_result
    # Verify output_schema hides internal scratchpad fields.
    assert set(seq_result.keys()) == {"word_count", "summary"}
    assert "cleaned_text" not in seq_result
    assert "keywords" not in seq_result
    assert "trace" not in seq_result
    # Verify exact linear execution order.
    assert executed_steps == ["normalize_text", "extract_metrics", "build_summary"]
    assert seq_result["word_count"] == 6
    assert "langgraph" in seq_result["summary"]
    assert "sequential" in seq_result["summary"]
    print("\nAll assertions passed.")
