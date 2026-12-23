"""Conditional Workflows in LangGraph (v1.0+, offline, zero API keys).

Demonstrates:
1. Pure, deterministic routing functions annotated with ``Literal[...]``.
2. ``add_conditional_edges`` paired with explicit ``path_map`` dictionaries.
3. A validation guard gate that short-circuits invalid requests early.
4. Multi-tier branching that reconverges into a shared finalization node.
"""

from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph


class ExpenseState(TypedDict):
    """Shared state for an expense approval conditional workflow."""

    employee: str
    amount: float
    category: str
    is_valid: bool
    risk_score: int
    status: str
    reason: str
    trace: Annotated[list[str], operator.add]


def validate_request(state: ExpenseState) -> dict[str, object]:
    """Gate 1: Verify required fields and positive amount before risk scoring."""
    if not state["employee"].strip():
        return {"is_valid": False, "reason": "Missing employee name", "trace": ["validate_request"]}
    if state["amount"] <= 0:
        return {"is_valid": False, "reason": "Amount must be positive", "trace": ["validate_request"]}
    if not state["category"].strip():
        return {"is_valid": False, "reason": "Missing expense category", "trace": ["validate_request"]}
    return {"is_valid": True, "reason": "Validation passed", "trace": ["validate_request"]}


def route_after_validation(state: ExpenseState) -> Literal["valid", "invalid"]:
    """Pure router: returns a logical outcome mapped via path_map."""
    return "valid" if state["is_valid"] else "invalid"


def score_risk(state: ExpenseState) -> dict[str, object]:
    """Compute a deterministic risk score from amount and category."""
    base = 10 if state["category"].lower() in {"software", "books", "travel"} else 30
    if state["amount"] <= 500:
        score = base
    elif state["amount"] <= 5000:
        score = base + 35
    else:
        score = base + 75
    return {"risk_score": score, "trace": ["score_risk"]}


def route_risk_tier(state: ExpenseState) -> Literal["low", "medium", "high"]:
    """Pure router: separates business policy tiers from node implementations."""
    if state["amount"] <= 500 and state["risk_score"] < 40:
        return "low"
    if state["amount"] <= 5000:
        return "medium"
    return "high"


def auto_approve(state: ExpenseState) -> dict[str, object]:
    """Approve low-risk requests automatically."""
    return {
        "status": "AUTO_APPROVED",
        "reason": f"Low-risk expense (${state['amount']:.2f}, score={state['risk_score']})",
        "trace": ["auto_approve"],
    }


def manager_review(state: ExpenseState) -> dict[str, object]:
    """Queue mid-tier requests for manager sign-off."""
    return {
        "status": "NEEDS_MANAGER",
        "reason": f"Mid-tier expense (${state['amount']:.2f}, score={state['risk_score']}) requires review",
        "trace": ["manager_review"],
    }


def reject_request(state: ExpenseState) -> dict[str, object]:
    """Reject invalid or high-risk requests while preserving any validation reason."""
    reason = state["reason"] if not state["is_valid"] else (
        f"Exceeds auto/manager limit (${state['amount']:.2f}, score={state['risk_score']})"
    )
    return {
        "status": "REJECTED",
        "reason": reason,
        "trace": ["reject_request"],
    }


def finalize(state: ExpenseState) -> dict[str, object]:
    """Shared convergence node executed on every terminal decision path."""
    return {"trace": ["finalize"]}


def build_expense_graph():
    """Construct and compile the conditional expense workflow."""
    builder = StateGraph(ExpenseState)
    builder.add_node("validate_request", validate_request)
    builder.add_node("score_risk", score_risk)
    builder.add_node("auto_approve", auto_approve)
    builder.add_node("manager_review", manager_review)
    builder.add_node("reject_request", reject_request)
    builder.add_node("finalize", finalize)

    builder.add_edge(START, "validate_request")

    # Logical labels in path_map decouple router logic from physical node names.
    builder.add_conditional_edges(
        "validate_request",
        route_after_validation,
        {
            "valid": "score_risk",
            "invalid": "reject_request",
        },
    )
    builder.add_conditional_edges(
        "score_risk",
        route_risk_tier,
        {
            "low": "auto_approve",
            "medium": "manager_review",
            "high": "reject_request",
        },
    )

    builder.add_edge("auto_approve", "finalize")
    builder.add_edge("manager_review", "finalize")
    builder.add_edge("reject_request", "finalize")
    builder.add_edge("finalize", END)
    return builder.compile()


def _make_request(employee: str, amount: float, category: str) -> ExpenseState:
    return {
        "employee": employee,
        "amount": amount,
        "category": category,
        "is_valid": False,
        "risk_score": 0,
        "status": "",
        "reason": "",
        "trace": [],
    }


if __name__ == "__main__":
    graph = build_expense_graph()

    cases = [
        ("invalid", _make_request("Alice", -10.0, "books"), "REJECTED",
         ["validate_request", "reject_request", "finalize"]),
        ("low", _make_request("Bob", 250.0, "software"), "AUTO_APPROVED",
         ["validate_request", "score_risk", "auto_approve", "finalize"]),
        ("medium", _make_request("Carol", 1200.0, "travel"), "NEEDS_MANAGER",
         ["validate_request", "score_risk", "manager_review", "finalize"]),
        ("high", _make_request("Dan", 9500.0, "travel"), "REJECTED",
         ["validate_request", "score_risk", "reject_request", "finalize"]),
    ]

    print("=== Conditional Workflow Decisions ===")
    for label, payload, expected_status, expected_trace in cases:
        result = graph.invoke(payload)
        print(
            f"  [{label:7s}] amount={payload['amount']:7.1f} -> "
            f"status={result['status']:13s} | path={result['trace']}"
        )
        assert result["status"] == expected_status
        assert result["trace"] == expected_trace

    print("\nAll assertions passed.")
