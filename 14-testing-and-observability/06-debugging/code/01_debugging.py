"""Offline debugging and time-travel inspection examples for LangGraph.

Demonstrates ``stream_mode="debug"``, ``get_state_history``, checkpoint
replay, and ``update_state`` branching (forking) using ``InMemorySaver`` and
``langgraph>=1.0.0`` with zero network calls or API keys.

Run:
    python 14-testing-and-observability/06-debugging/code/01_debugging.py
"""

from __future__ import annotations

import operator
from typing import Annotated, Any
from typing_extensions import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph


class DraftState(TypedDict, total=False):
    """State schema for a multi-step document drafting pipeline."""

    topic: str
    tone: str
    outline: str
    draft: str
    steps: Annotated[list[str], operator.add]


def create_outline(state: DraftState) -> dict[str, Any]:
    """Generate a deterministic outline based on topic and tone."""
    tone = state.get("tone", "casual")
    return {
        "outline": f"[{tone}] Intro -> Core -> Summary on {state['topic']}",
        "steps": ["outline"],
    }


def write_draft(state: DraftState) -> dict[str, Any]:
    """Produce final draft text from the outline."""
    tone = state.get("tone", "casual")
    return {
        "draft": f"Draft ({tone}): {state.get('outline', '')}",
        "steps": [f"draft:{tone}"],
    }


def build_draft_graph(checkpointer: InMemorySaver | None = None):
    """Compile drafting graph with checkpointing enabled for time-travel debugging."""
    builder = StateGraph(DraftState)
    builder.add_node("create_outline", create_outline)
    builder.add_node("write_draft", write_draft)
    builder.add_edge(START, "create_outline")
    builder.add_edge("create_outline", "write_draft")
    builder.add_edge("write_draft", END)
    return builder.compile(checkpointer=checkpointer or InMemorySaver())


def test_debug_stream_events() -> None:
    """Capture structured task/task_result events via stream_mode='debug'."""
    graph = build_draft_graph()
    config = {"configurable": {"thread_id": "dbg-stream-1"}}

    events: list[dict[str, Any]] = list(
        graph.stream(
            {"topic": "checkpointing", "tone": "technical"},
            config=config,
            stream_mode="debug",
        )
    )
    event_types = {e["type"] for e in events}
    assert "task" in event_types
    assert "task_result" in event_types
    assert len(events) >= 4


def test_time_travel_replay_and_fork() -> None:
    """Inspect history, replay from an earlier checkpoint, and fork state."""
    graph = build_draft_graph()
    config = {"configurable": {"thread_id": "dbg-time-travel"}}

    initial = graph.invoke({"topic": "observability", "tone": "casual"}, config=config)
    assert initial["draft"].startswith("Draft (casual):")

    # History is ordered newest -> oldest
    history = list(graph.get_state_history(config))
    assert len(history) >= 3

    # Locate the checkpoint right before write_draft ran
    pre_draft_snapshot = next(
        snap for snap in history if snap.next == ("write_draft",)
    )
    assert pre_draft_snapshot.values["steps"] == ["outline"]

    # Fork from the earlier checkpoint with a new tone using update_state
    fork_config = graph.update_state(
        pre_draft_snapshot.config,
        {"tone": "executive"},
    )
    forked_result = graph.invoke(None, config=fork_config)
    assert forked_result["tone"] == "executive"
    assert forked_result["draft"].startswith("Draft (executive):")
    assert "draft:executive" in forked_result["steps"]

    # Original latest checkpoint remains unmodified on its own lineage
    original_latest = next(
        snap for snap in graph.get_state_history(config)
        if snap.values.get("draft", "").startswith("Draft (casual):")
    )
    assert original_latest.values["tone"] == "casual"


def main() -> None:
    """Run all offline debugging and time-travel checks."""
    tests = [
        test_debug_stream_events,
        test_time_travel_replay_and_fork,
    ]
    for fn in tests:
        fn()
        print(f"PASS: {fn.__name__}")
    print(f"All {len(tests)} debugging checks passed.")


if __name__ == "__main__":
    main()
