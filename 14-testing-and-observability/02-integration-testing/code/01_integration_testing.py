"""Offline integration testing examples for compiled LangGraph workflows.

Demonstrates multi-turn checkpoint persistence with ``InMemorySaver``, thread
isolation, and human-in-the-loop ``interrupt`` / ``Command(resume=...)`` paths
using ``langgraph>=1.0.0`` with zero external dependencies.

Run:
    python 14-testing-and-observability/02-integration-testing/code/01_integration_testing.py
"""

from __future__ import annotations

import operator
from typing import Annotated, Any
from typing_extensions import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class ExpenseState(TypedDict, total=False):
    """State schema for an expense approval integration workflow."""

    employee: str
    amount: float
    reason: str
    approved: bool
    reviewer_note: str
    history: Annotated[list[str], operator.add]


def submit_expense(state: ExpenseState) -> dict[str, Any]:
    """Record expense submission in history."""
    return {
        "history": [
            f"submitted:{state['employee']}:{state['amount']:.2f}"
        ]
    }


def policy_gate(state: ExpenseState) -> str:
    """Route expenses over 100.0 to manual manager approval."""
    if state.get("amount", 0.0) > 100.0:
        return "manager_approval"
    return "auto_approve"


def auto_approve(state: ExpenseState) -> dict[str, Any]:
    """Automatically approve expenses within self-service limit."""
    return {
        "approved": True,
        "reviewer_note": "auto-approved under policy limit",
        "history": ["auto_approved"],
    }


def manager_approval(state: ExpenseState) -> dict[str, Any]:
    """Pause execution using interrupt() and wait for manager decision."""
    decision = interrupt(
        {
            "kind": "expense_approval",
            "employee": state["employee"],
            "amount": state["amount"],
            "reason": state.get("reason", ""),
        }
    )
    approved = bool(decision.get("approved", False))
    note = str(decision.get("note", ""))
    status = "approved" if approved else "rejected"
    return {
        "approved": approved,
        "reviewer_note": note,
        "history": [f"manager_{status}:{note}"],
    }


def finalize_expense(state: ExpenseState) -> dict[str, Any]:
    """Append terminal status marker to audit history."""
    outcome = "paid" if state.get("approved") else "closed_unpaid"
    return {"history": [f"finalized:{outcome}"]}


def build_expense_graph(checkpointer: InMemorySaver | None = None):
    """Compile the expense workflow with an optional isolated checkpointer."""
    builder = StateGraph(ExpenseState)
    builder.add_node("submit", submit_expense)
    builder.add_node("auto_approve", auto_approve)
    builder.add_node("manager_approval", manager_approval)
    builder.add_node("finalize", finalize_expense)

    builder.add_edge(START, "submit")
    builder.add_conditional_edges(
        "submit",
        policy_gate,
        {
            "auto_approve": "auto_approve",
            "manager_approval": "manager_approval",
        },
    )
    builder.add_edge("auto_approve", "finalize")
    builder.add_edge("manager_approval", "finalize")
    builder.add_edge("finalize", END)
    return builder.compile(checkpointer=checkpointer or InMemorySaver())


def test_auto_approve_end_to_end() -> None:
    """Verify low-value expenses complete end-to-end without interruption."""
    graph = build_expense_graph()
    config = {"configurable": {"thread_id": "exp-auto-1"}}
    result = graph.invoke(
        {"employee": "alice", "amount": 45.0, "reason": "books"},
        config=config,
    )
    assert result["approved"] is True
    assert result["history"] == [
        "submitted:alice:45.00",
        "auto_approved",
        "finalized:paid",
    ]
    assert "__interrupt__" not in result


def test_interrupt_and_resume_approved_and_rejected() -> None:
    """Verify interrupt payload, pause state, and both resume outcomes."""
    graph = build_expense_graph()

    # Thread A: approved after interrupt
    cfg_a = {"configurable": {"thread_id": "exp-mgr-approve"}}
    paused_a = graph.invoke(
        {"employee": "bob", "amount": 250.0, "reason": "conference pass"},
        config=cfg_a,
    )
    assert "__interrupt__" in paused_a
    payload_a = paused_a["__interrupt__"][0].value
    assert payload_a["employee"] == "bob"
    assert payload_a["amount"] == 250.0

    # Confirm graph is actually paused before manager_approval finishes
    snapshot_a = graph.get_state(cfg_a)
    assert snapshot_a.next == ("manager_approval",)

    resumed_a = graph.invoke(
        Command(resume={"approved": True, "note": "within Q4 budget"}),
        config=cfg_a,
    )
    assert resumed_a["approved"] is True
    assert resumed_a["history"][-1] == "finalized:paid"

    # Thread B: rejected after interrupt
    cfg_b = {"configurable": {"thread_id": "exp-mgr-reject"}}
    paused_b = graph.invoke(
        {"employee": "carol", "amount": 900.0, "reason": "hardware upgrade"},
        config=cfg_b,
    )
    assert "__interrupt__" in paused_b
    resumed_b = graph.invoke(
        Command(resume={"approved": False, "note": "defer to next cycle"}),
        config=cfg_b,
    )
    assert resumed_b["approved"] is False
    assert resumed_b["history"][-1] == "finalized:closed_unpaid"


def test_thread_isolation_with_shared_checkpointer() -> None:
    """Verify two thread_ids sharing one InMemorySaver never leak state."""
    saver = InMemorySaver()
    graph = build_expense_graph(checkpointer=saver)

    cfg_1 = {"configurable": {"thread_id": "isolated-1"}}
    cfg_2 = {"configurable": {"thread_id": "isolated-2"}}

    graph.invoke({"employee": "dan", "amount": 20.0}, config=cfg_1)
    graph.invoke({"employee": "eve", "amount": 80.0}, config=cfg_2)

    state_1 = graph.get_state(cfg_1).values
    state_2 = graph.get_state(cfg_2).values

    assert state_1["employee"] == "dan"
    assert state_2["employee"] == "eve"
    assert state_1["history"] != state_2["history"]


def main() -> None:
    """Run all offline integration test checks."""
    tests = [
        test_auto_approve_end_to_end,
        test_interrupt_and_resume_approved_and_rejected,
        test_thread_isolation_with_shared_checkpointer,
    ]
    for fn in tests:
        fn()
        print(f"PASS: {fn.__name__}")
    print(f"All {len(tests)} integration tests passed.")


if __name__ == "__main__":
    main()
