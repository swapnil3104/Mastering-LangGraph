"""State persistence and time-travel example: inspect, replay, and fork history.

Demonstrates:
- Recording a multi-step execution with ``InMemorySaver``.
- Walking historical ``StateSnapshot`` entries via ``get_state_history``.
- **Replaying** from an earlier ``checkpoint_id`` via ``graph.invoke(None, past_config)``.
- **Forking** a branch via ``graph.update_state(past_config, values, as_node=...)``
  without overwriting the original execution branch.

Runs completely offline with zero API keys or network calls.
Requires: ``langgraph>=1.0.0``.

Run:
    python 08-memory-and-persistence/05-state-persistence/code/01_state_persistence.py
"""

from __future__ import annotations

from typing import TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph


class ArticleState(TypedDict):
    """State for a two-stage article drafting workflow."""

    topic: str
    outline: str
    draft: str


def create_outline(state: ArticleState) -> dict[str, str]:
    """Generate a deterministic outline from the topic."""
    return {"outline": f"Outline[{state['topic']}]: Intro -> Mechanics -> Best Practices"}


def write_draft(state: ArticleState) -> dict[str, str]:
    """Expand the outline into a final draft."""
    return {"draft": f"DRAFT BASED ON :: {state['outline']}"}


def build_graph():
    """Compile the workflow with an in-memory checkpointer."""
    builder = StateGraph(ArticleState)
    builder.add_node("create_outline", create_outline)
    builder.add_node("write_draft", write_draft)
    builder.add_edge(START, "create_outline")
    builder.add_edge("create_outline", "write_draft")
    builder.add_edge("write_draft", END)
    return builder.compile(checkpointer=InMemorySaver())


def main() -> None:
    """Run original execution, replay a past step, and fork with a new topic."""
    graph = build_graph()
    base_config: RunnableConfig = {"configurable": {"thread_id": "article-42"}}

    # 1. Original run.
    original = graph.invoke(
        {"topic": "LangGraph Checkpointers", "outline": "", "draft": ""},
        config=base_config,
    )
    print("Original draft:", original["draft"])
    assert "LangGraph Checkpointers" in original["draft"]

    # 2. Inspect history and locate the snapshot right before `write_draft`.
    history = list(graph.get_state_history(base_config))
    before_draft = next(snap for snap in history if snap.next == ("write_draft",))
    original_cp_id = history[0].config["configurable"]["checkpoint_id"]
    print("Found checkpoint before write_draft:", before_draft.config["configurable"]["checkpoint_id"])

    # 3. Replay from that historical checkpoint (re-executes write_draft only).
    replayed = graph.invoke(None, config=before_draft.config)
    assert replayed["draft"] == original["draft"]

    # 4. Fork execution by mutating `outline` as if produced by `create_outline`.
    fork_config = graph.update_state(
        before_draft.config,
        values={"outline": "Outline[Time-Travel Debugging]: Replay -> Fork -> Audit"},
        as_node="create_outline",
    )
    forked = graph.invoke(None, config=fork_config)
    print("Forked draft:  ", forked["draft"])
    assert "Time-Travel Debugging" in forked["draft"]

    # 5. Verify the original checkpoint is still preserved in immutable history.
    updated_history = list(graph.get_state_history(base_config))
    preserved_ids = {snap.config["configurable"]["checkpoint_id"] for snap in updated_history}
    assert original_cp_id in preserved_ids
    assert len(updated_history) > len(history)

    print("State persistence and time-travel assertions passed.")


if __name__ == "__main__":
    main()
