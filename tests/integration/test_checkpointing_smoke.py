"""Offline integration tests verifying InMemorySaver checkpointing & isolation."""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph


class NoteState(TypedDict):
    notes: Annotated[list[str], operator.add]


def test_checkpointing_persists_and_isolates_threads(make_thread_config) -> None:
    """Verify separate thread_ids keep independent state across multiple invokes."""

    def append_note(state: NoteState) -> dict:
        return {}

    builder = StateGraph(NoteState)
    builder.add_node("record", append_note)
    builder.add_edge(START, "record")
    builder.add_edge("record", END)

    app = builder.compile(checkpointer=InMemorySaver())

    alice_cfg = make_thread_config("alice")
    bob_cfg = make_thread_config("bob")

    app.invoke({"notes": ["alice_1"]}, config=alice_cfg)
    alice_final = app.invoke({"notes": ["alice_2"]}, config=alice_cfg)
    bob_final = app.invoke({"notes": ["bob_1"]}, config=bob_cfg)

    assert alice_final["notes"] == ["alice_1", "alice_2"]
    assert bob_final["notes"] == ["bob_1"]

    history = list(app.get_state_history(alice_cfg))
    assert len(history) >= 2
