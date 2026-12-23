"""Checkpointing example demonstrating superstep snapshots and metadata inspection.

Demonstrates:
- How LangGraph creates a checkpoint after every superstep automatically.
- Inspecting ``StateSnapshot`` attributes: ``values``, ``next``, ``config``,
  ``metadata``, ``parent_config``, and ``created_at``.
- Tracing how ``checkpoint_id`` chains form a parent-child linked list.
- Showing a clean backend-factory pattern for swapping ``InMemorySaver``,
  ``SqliteSaver``, and ``PostgresSaver`` (runs with ``InMemorySaver`` offline).

Runs completely offline with zero API keys or network calls.
Requires: ``langgraph>=1.0.0``.

Run:
    python 08-memory-and-persistence/03-checkpointing/code/01_checkpointing.py
"""

from __future__ import annotations

from typing import TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph


class PipelineState(TypedDict):
    """State tracked across a three-step deterministic pipeline."""

    raw_text: str
    cleaned_text: str
    word_count: int
    summary: str


def clean_node(state: PipelineState) -> dict[str, str]:
    """Step 1: normalize whitespace and casing."""
    cleaned = " ".join(state["raw_text"].strip().split()).lower()
    return {"cleaned_text": cleaned}


def count_node(state: PipelineState) -> dict[str, int]:
    """Step 2: count words in the cleaned text."""
    return {"word_count": len(state["cleaned_text"].split())}


def summarize_node(state: PipelineState) -> dict[str, str]:
    """Step 3: produce a compact summary string."""
    return {"summary": f"'{state['cleaned_text']}' ({state['word_count']} words)"}


def build_pipeline(checkpointer: BaseCheckpointSaver):
    """Compile the pipeline with any pluggable BaseCheckpointSaver backend."""
    builder = StateGraph(PipelineState)
    builder.add_node("clean", clean_node)
    builder.add_node("count", count_node)
    builder.add_node("summarize", summarize_node)
    builder.add_edge(START, "clean")
    builder.add_edge("clean", "count")
    builder.add_edge("count", "summarize")
    builder.add_edge("summarize", END)
    return builder.compile(checkpointer=checkpointer)


def main() -> None:
    """Execute pipeline and verify every superstep checkpoint in the chain."""
    # Swap with SqliteSaver.from_conn_string("state.db") or PostgresSaver in production.
    checkpointer = InMemorySaver()
    graph = build_pipeline(checkpointer)
    config: RunnableConfig = {"configurable": {"thread_id": "job-001"}}

    result = graph.invoke(
        {
            "raw_text": "  LangGraph   Checkpointing   Rocks  ",
            "cleaned_text": "",
            "word_count": 0,
            "summary": "",
        },
        config=config,
    )
    print("Final result:", result["summary"])
    assert result["word_count"] == 3

    # get_state_history returns snapshots newest-first.
    history = list(graph.get_state_history(config))
    print(f"Captured {len(history)} checkpoints:")
    for idx, snap in enumerate(history):
        cp_id = snap.config["configurable"]["checkpoint_id"]
        parent_id = (
            snap.parent_config["configurable"]["checkpoint_id"]
            if snap.parent_config
            else None
        )
        step = snap.metadata.get("step") if snap.metadata else None
        print(
            f"  [{idx}] step={step} cp_id={cp_id[:8]}... "
            f"parent={parent_id[:8] + '...' if parent_id else None} "
            f"next={snap.next} word_count={snap.values.get('word_count')}"
        )

    # Expect at least input + clean + count + summarize (+ initial empty snapshot).
    assert len(history) >= 4

    # Verify latest checkpoint is complete and linked to its parent.
    latest = graph.get_state(config)
    assert latest.next == ()
    assert latest.values["summary"] == "'langgraph checkpointing rocks' (3 words)"
    assert latest.parent_config is not None

    # Verify the parent-child chain connects sequentially without breaks.
    for newer, older in zip(history, history[1:]):
        assert newer.parent_config is not None
        assert (
            newer.parent_config["configurable"]["checkpoint_id"]
            == older.config["configurable"]["checkpoint_id"]
        )

    print("Checkpointing assertions passed.")


if __name__ == "__main__":
    main()
