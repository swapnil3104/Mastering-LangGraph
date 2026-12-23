"""Offline State Modification example using langgraph>=1.0.0.

Demonstrates:
1. Out-of-band editing with ``get_state()`` + ``update_state(..., as_node=...)``
   at a static breakpoint, including reducer append semantics.
2. Time-travel checkpoint history inspection via ``get_state_history()`` and
   non-destructive forking from a historical ``checkpoint_id``.
3. Comparison with dynamic in-node editing via ``interrupt()`` + ``Command(resume=...)``.

No API keys or network access required.
"""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class ReplyState(TypedDict):
    """State for drafting and dispatching a customer reply."""

    ticket_id: str
    recipient: str
    body: str
    dispatched_to: str
    audit_log: Annotated[list[str], operator.add]


def draft_reply(state: ReplyState) -> dict:
    """Create an initial reply draft (simulates an AI draft)."""
    return {
        "body": f"Draft response for {state['ticket_id']}",
        "audit_log": [f"drafted reply for {state['recipient']}"],
    }


def dispatch(state: ReplyState) -> dict:
    """Simulated outbound dispatch side effect."""
    return {
        "dispatched_to": state["recipient"],
        "audit_log": [f"dispatched to {state['recipient']}"],
    }


def build_static_edit_graph():
    """Graph paused before dispatch for out-of-band update_state() edits."""
    builder = StateGraph(ReplyState)
    builder.add_node("draft_reply", draft_reply)
    builder.add_node("dispatch", dispatch)
    builder.add_edge(START, "draft_reply")
    builder.add_edge("draft_reply", "dispatch")
    builder.add_edge("dispatch", END)
    return builder.compile(
        checkpointer=InMemorySaver(),
        interrupt_before=["dispatch"],
    )


def human_edit_gate(state: ReplyState) -> dict:
    """Dynamic in-node edit pattern using interrupt() + Command(resume=...)."""
    edits = interrupt(
        {
            "ticket_id": state["ticket_id"],
            "recipient": state["recipient"],
            "body": state["body"],
            "prompt": "Provide updated recipient and/or body to dispatch.",
        }
    )
    new_recipient = str(edits.get("recipient", state["recipient"]))
    new_body = str(edits.get("body", state["body"]))
    return {
        "recipient": new_recipient,
        "body": new_body,
        "audit_log": [f"in-node edit set recipient={new_recipient}"],
    }


def build_dynamic_edit_graph():
    """Graph using dynamic interrupt() for planned in-node state edits."""
    builder = StateGraph(ReplyState)
    builder.add_node("draft_reply", draft_reply)
    builder.add_node("human_edit_gate", human_edit_gate)
    builder.add_node("dispatch", dispatch)
    builder.add_edge(START, "draft_reply")
    builder.add_edge("draft_reply", "human_edit_gate")
    builder.add_edge("human_edit_gate", "dispatch")
    builder.add_edge("dispatch", END)
    return builder.compile(checkpointer=InMemorySaver())


def make_reply(ticket_id: str, recipient: str) -> ReplyState:
    return {
        "ticket_id": ticket_id,
        "recipient": recipient,
        "body": "",
        "dispatched_to": "",
        "audit_log": [],
    }


if __name__ == "__main__":
    print("=== Part 1: Out-of-band update_state() with as_node ===")
    graph = build_static_edit_graph()
    cfg = {"configurable": {"thread_id": "reply-1"}}

    graph.invoke(make_reply("T-100", "wrong@example.com"), cfg)
    snap = graph.get_state(cfg)
    assert snap.next == ("dispatch",)
    assert snap.values["recipient"] == "wrong@example.com"
    print(f"Paused before: {snap.next} | recipient={snap.values['recipient']}")

    # Explicitly attribute the edit to 'draft_reply' so .next remains ('dispatch',).
    # Note: 'audit_log' uses operator.add, so this entry is APPENDED, not overwritten.
    updated_cfg = graph.update_state(
        cfg,
        {
            "recipient": "billing@example.com",
            "body": "Updated refund details",
            "audit_log": ["human updated recipient via update_state"],
        },
        as_node="draft_reply",
    )
    edited_snap = graph.get_state(updated_cfg)
    assert edited_snap.next == ("dispatch",)
    assert edited_snap.metadata.get("source") == "update"
    assert len(edited_snap.values["audit_log"]) == 2
    print(
        f"After update_state: next={edited_snap.next} | "
        f"recipient={edited_snap.values['recipient']} | "
        f"audit_len={len(edited_snap.values['audit_log'])}"
    )

    final = graph.invoke(None, updated_cfg)
    assert final["dispatched_to"] == "billing@example.com"
    assert final["body"] == "Updated refund details"
    assert len(final["audit_log"]) == 3
    print(f"Dispatched to: {final['dispatched_to']} | body={final['body']}")

    print("\n=== Part 2: Time-travel fork from earlier checkpoint ===")
    history = list(graph.get_state_history(cfg))
    print(f"Checkpoints recorded: {len(history)}")
    # Locate the original draft_reply checkpoint (source='loop', next=('dispatch',)).
    original_draft = next(
        s
        for s in history
        if s.next == ("dispatch",) and s.metadata.get("source") == "loop"
    )
    fork_cfg = graph.update_state(
        original_draft.config,
        {
            "recipient": "legal@example.com",
            "audit_log": ["forked from draft_reply to legal"],
        },
        as_node="draft_reply",
    )
    fork_final = graph.invoke(None, fork_cfg)
    assert fork_final["dispatched_to"] == "legal@example.com"

    # Confirm the original completed checkpoint is untouched.
    orig_done = graph.get_state(final_cfg := updated_cfg)
    assert orig_done.values["recipient"] == "billing@example.com"
    # Verify original branch end snapshot still exists in history.
    orig_end = next(
        s for s in graph.get_state_history(cfg) if s.values["dispatched_to"] == "billing@example.com"
    )
    assert orig_end.values["dispatched_to"] == "billing@example.com"
    assert final_cfg["configurable"]["checkpoint_id"] != fork_cfg["configurable"]["checkpoint_id"]
    print(f"Fork dispatched to: {fork_final['dispatched_to']}")
    print(f"Original latest checkpoint still dispatched to: {orig_end.values['dispatched_to']}")

    print("\n=== Part 3: Dynamic in-node edit via interrupt() + Command(resume=...) ===")
    dyn_graph = build_dynamic_edit_graph()
    dyn_cfg = {"configurable": {"thread_id": "reply-2"}}
    paused = dyn_graph.invoke(make_reply("T-200", "temp@example.com"), dyn_cfg)
    assert "__interrupt__" in paused
    dyn_done = dyn_graph.invoke(
        Command(resume={"recipient": "vip@example.com", "body": "Approved VIP draft"}),
        dyn_cfg,
    )
    assert dyn_done["dispatched_to"] == "vip@example.com"
    assert dyn_done["body"] == "Approved VIP draft"
    print(
        f"In-node edit final recipient: {dyn_done['dispatched_to']} | "
        f"body={dyn_done['body']}"
    )

    print("\nAll state modification assertions passed.")
