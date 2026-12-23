"""Offline Human-in-the-Loop fundamentals example using langgraph>=1.0.0.

Demonstrates:
- Auto-approval for low-risk expense reports (no interrupt).
- Dynamic ``interrupt(payload)`` for high-value expenses.
- Resuming paused workflows with ``Command(resume=...)`` and ``InMemorySaver``.
- Keeping side effects strictly *after* human approval in a separate node.

No API keys or network access required.
"""

from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

AUTO_APPROVE_LIMIT = 250.0


class ExpenseState(TypedDict):
    """State carried across expense triage, review, and processing."""

    expense_id: str
    employee: str
    amount: float
    category: str
    needs_review: bool
    status: Literal["pending", "approved", "rejected"]
    approver: str
    reason: str
    ledger_tx_id: str
    audit_log: Annotated[list[str], operator.add]


def triage_expense(state: ExpenseState) -> dict:
    """Classify an expense deterministically without side effects."""
    needs_review = state["amount"] > AUTO_APPROVE_LIMIT
    if needs_review:
        return {
            "needs_review": True,
            "audit_log": [
                f"{state['expense_id']}: amount ${state['amount']:.2f} exceeds "
                f"${AUTO_APPROVE_LIMIT:.2f}; routing to manager review"
            ],
        }
    return {
        "needs_review": False,
        "status": "approved",
        "approver": "policy-auto",
        "reason": "Within auto-approval limit",
        "audit_log": [
            f"{state['expense_id']}: auto-approved (${state['amount']:.2f})"
        ],
    }


def route_after_triage(state: ExpenseState) -> Literal["manager_review", "process_expense"]:
    """Send high-value expenses to human review; auto-approved ones to processing."""
    return "manager_review" if state["needs_review"] else "process_expense"


def manager_review(state: ExpenseState) -> dict:
    """Pause execution via interrupt() and wait for a manager decision.

    Everything before ``interrupt()`` must be pure/idempotent because LangGraph
    re-executes this node from line 1 when resuming with ``Command(resume=...)``.
    """
    payload = {
        "expense_id": state["expense_id"],
        "employee": state["employee"],
        "amount": state["amount"],
        "category": state["category"],
        "prompt": "Approve or reject this expense report.",
    }
    decision = interrupt(payload)

    approved = bool(decision.get("approved", False))
    approver = str(decision.get("approver", "unknown-reviewer"))
    reason = str(decision.get("reason", "No reason provided"))
    status: Literal["approved", "rejected"] = "approved" if approved else "rejected"

    return {
        "status": status,
        "approver": approver,
        "reason": reason,
        "audit_log": [f"{state['expense_id']}: {status} by {approver} ({reason})"],
    }


def route_after_review(state: ExpenseState) -> Literal["process_expense", "record_rejection"]:
    """Execute payout only if the human explicitly approved."""
    return "process_expense" if state["status"] == "approved" else "record_rejection"


def process_expense(state: ExpenseState) -> dict:
    """Simulated payout side effect executed only after approval."""
    tx_id = f"TX-{state['expense_id']}"
    return {
        "ledger_tx_id": tx_id,
        "audit_log": [f"{state['expense_id']}: reimbursed via {tx_id}"],
    }


def record_rejection(state: ExpenseState) -> dict:
    """Record a rejected expense without issuing any payout."""
    return {
        "ledger_tx_id": "",
        "audit_log": [f"{state['expense_id']}: closed without payout"],
    }


def build_expense_graph():
    """Compile the HITL expense triage graph with an in-memory checkpointer."""
    builder = StateGraph(ExpenseState)
    builder.add_node("triage_expense", triage_expense)
    builder.add_node("manager_review", manager_review)
    builder.add_node("process_expense", process_expense)
    builder.add_node("record_rejection", record_rejection)

    builder.add_edge(START, "triage_expense")
    builder.add_conditional_edges(
        "triage_expense",
        route_after_triage,
        {"manager_review": "manager_review", "process_expense": "process_expense"},
    )
    builder.add_conditional_edges(
        "manager_review",
        route_after_review,
        {"process_expense": "process_expense", "record_rejection": "record_rejection"},
    )
    builder.add_edge("process_expense", END)
    builder.add_edge("record_rejection", END)

    # A checkpointer is mandatory whenever a graph uses interrupt().
    return builder.compile(checkpointer=InMemorySaver())


def make_initial_state(
    expense_id: str,
    employee: str,
    amount: float,
    category: str,
) -> ExpenseState:
    """Create a clean initial ExpenseState dictionary."""
    return {
        "expense_id": expense_id,
        "employee": employee,
        "amount": amount,
        "category": category,
        "needs_review": False,
        "status": "pending",
        "approver": "",
        "reason": "",
        "ledger_tx_id": "",
        "audit_log": [],
    }


if __name__ == "__main__":
    graph = build_expense_graph()

    print("=== Case 1: Low-value expense (auto-approved) ===")
    cfg1 = {"configurable": {"thread_id": "expense-101"}}
    res1 = graph.invoke(make_initial_state("EXP-101", "Alex", 120.0, "meals"), cfg1)
    assert "__interrupt__" not in res1
    assert res1["status"] == "approved"
    assert res1["ledger_tx_id"] == "TX-EXP-101"
    print(f"Status: {res1['status']} | Audit entries: {len(res1['audit_log'])}")

    print("\n=== Case 2: High-value expense (paused -> approved) ===")
    cfg2 = {"configurable": {"thread_id": "expense-202"}}
    paused2 = graph.invoke(
        make_initial_state("EXP-202", "Maya", 1250.0, "equipment"), cfg2
    )
    assert "__interrupt__" in paused2
    payload2 = paused2["__interrupt__"][0].value
    assert payload2["expense_id"] == "EXP-202"
    print(f"Pending interrupt payload: {payload2}")

    res2 = graph.invoke(
        Command(
            resume={
                "approved": True,
                "approver": "manager-chen",
                "reason": "Approved home-office monitor",
            }
        ),
        cfg2,
    )
    assert "__interrupt__" not in res2
    assert res2["status"] == "approved"
    assert res2["approver"] == "manager-chen"
    assert res2["ledger_tx_id"] == "TX-EXP-202"
    print(f"Resumed status: {res2['status']} | Approver: {res2['approver']}")

    print("\n=== Case 3: High-value expense (paused -> rejected) ===")
    cfg3 = {"configurable": {"thread_id": "expense-303"}}
    paused3 = graph.invoke(
        make_initial_state("EXP-303", "Devon", 4800.0, "travel"), cfg3
    )
    assert "__interrupt__" in paused3
    print(f"Pending interrupt payload: {paused3['__interrupt__'][0].value}")

    res3 = graph.invoke(
        Command(
            resume={
                "approved": False,
                "approver": "manager-chen",
                "reason": "Missing conference pre-approval",
            }
        ),
        cfg3,
    )
    assert res3["status"] == "rejected"
    assert res3["ledger_tx_id"] == ""
    print(f"Resumed status: {res3['status']} | Reason: {res3['reason']}")

    print("\nAll HITL fundamentals assertions passed.")
