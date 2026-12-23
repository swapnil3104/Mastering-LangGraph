"""Offline demonstration of LangGraph (>=1.0.0) time travel: inspect, replay, fork.

Covers:
1. Running a multi-step pipeline backed by InMemorySaver.
2. Walking get_state_history() (newest -> oldest) to inspect snapshots and checkpoint_ids.
3. Replaying deterministically from a past checkpoint with invoke(None, snap.config).
4. Forking an alternate timeline via update_state(..., as_node=...) while preserving
   the original timeline intact in checkpoint history.

Requires langgraph>=1.0.0. No API keys or network access required.
"""

from __future__ import annotations

from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph


class ReviewState(TypedDict):
    """State tracking a draft through scoring and finalization."""

    topic: str
    draft: str
    score: int
    status: str


def draft_node(state: ReviewState) -> dict[str, str]:
    """Produce an intentionally weak initial draft."""
    return {"draft": f"quick rough draft about {state['topic']}"}


def review_node(state: ReviewState) -> dict[str, object]:
    """Score the draft deterministically based on keywords/length."""
    text = state["draft"].lower()
    if "verified" in text and "citations" in text:
        return {"score": 95, "status": "approved"}
    return {"score": 45, "status": "rejected"}


def finalize_node(state: ReviewState) -> dict[str, str]:
    """Summarize final decision."""
    return {"status": state["status"]}


def build_review_graph():
    """Compile the review pipeline with InMemorySaver for time travel."""
    builder = StateGraph(ReviewState)
    builder.add_node("draft", draft_node)
    builder.add_node("review", review_node)
    builder.add_node("finalize", finalize_node)

    builder.add_edge(START, "draft")
    builder.add_edge("draft", "review")
    builder.add_edge("review", "finalize")
    builder.add_edge("finalize", END)
    return builder.compile(checkpointer=InMemorySaver())


def main() -> None:
    """Demonstrate history inspection, exact replay, and non-destructive forking."""
    graph = build_review_graph()
    config = {"configurable": {"thread_id": "tt-demo-1"}}

    print("=== 1. Original Timeline ===")
    original = graph.invoke(
        {"topic": "LangGraph", "draft": "", "score": 0, "status": ""},
        config=config,
    )
    print(f"Original result: status={original['status']} | score={original['score']} | draft='{original['draft']}'")
    assert original["status"] == "rejected"
    assert original["score"] == 45

    print("\n=== 2. Checkpoint History (newest -> oldest) ===")
    history = list(graph.get_state_history(config))
    for snap in history:
        step = snap.metadata.get("step")
        print(f"step={step:>2} | next={snap.next} | status={snap.values.get('status')!r}")

    assert history[0].next == ()
    assert history[0].values["status"] == "rejected"
    original_end_id = history[0].config["configurable"]["checkpoint_id"]

    # Locate the checkpoint right AFTER 'draft' executed (so 'review' is next).
    before_review = next(s for s in history if s.next == ("review",))

    print("\n=== 3. Replay from step=1 (unchanged) ===")
    replayed = graph.invoke(None, config=before_review.config)
    print(f"Replay result: status={replayed['status']} | score={replayed['score']}")
    assert replayed["status"] == "rejected"
    assert replayed["score"] == 45

    print("\n=== 4. Fork from step=1 with edited draft ===")
    fork_config = graph.update_state(
        before_review.config,
        {"draft": "verified detailed draft with citations"},
        as_node="draft",
    )
    forked_id = fork_config["configurable"]["checkpoint_id"]
    assert forked_id != original_end_id

    forked = graph.invoke(None, config=fork_config)
    print(f"Forked result: status={forked['status']} | score={forked['score']} | draft='{forked['draft']}'")
    assert forked["status"] == "approved"
    assert forked["score"] == 95

    # Verify original terminal checkpoint is STILL preserved untouched in history!
    all_history = list(graph.get_state_history(config))
    preserved_orig = next(
        s for s in all_history if s.config["configurable"]["checkpoint_id"] == original_end_id
    )
    print(f"Original checkpoint still preserved in history: status={preserved_orig.values['status']!r}")
    assert preserved_orig.values["status"] == "rejected"
    assert len(all_history) > len(history)

    print("All time travel assertions passed.")


if __name__ == "__main__":
    main()
