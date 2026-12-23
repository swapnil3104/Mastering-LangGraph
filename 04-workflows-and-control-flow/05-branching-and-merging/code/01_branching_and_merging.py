"""Branching and Merging in LangGraph (v1.0+, offline, zero API keys).

Demonstrates:
1. Conditional multi-branch fan-out (returning ``list[str]`` from a router).
2. Asymmetric / uneven branch depths:
   - ``check_inventory`` (1 hop, always runs)
   - ``calculate_customs`` (1 hop, international only)
   - ``screen_fraud -> enrich_risk_profile`` (2 hops, amount > 500 only)
3. Exact-once synchronization via ``add_node("merge_decision", ..., defer=True)``
   so the merge node waits for ALL active branches—even multi-hop optional ones—
   and never fires prematurely.
"""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph


def merge_dicts(left: dict[str, object], right: dict[str, object]) -> dict[str, object]:
    """Pure non-mutating dict merge reducer."""
    return {**left, **right}


class OrderState(TypedDict):
    """State schema supporting optional asymmetric branches."""

    order_id: str
    amount: float
    country: str
    in_stock: bool
    raw_fraud_flag: bool
    branch_results: Annotated[dict[str, object], merge_dicts]
    notes: Annotated[list[str], operator.add]
    trace: Annotated[list[str], operator.add]
    approved: bool
    summary: str


def intake_order(state: OrderState) -> dict[str, object]:
    """Entry node that logs intake before conditional multi-branch fan-out."""
    return {"trace": ["intake_order"]}


def select_branches(state: OrderState) -> list[str]:
    """Choose which subset of checks to run concurrently for this order."""
    targets = ["check_inventory"]
    if state["amount"] > 500:
        targets.append("screen_fraud")
    if state["country"] != "US":
        targets.append("calculate_customs")
    return targets


def check_inventory(state: OrderState) -> dict[str, object]:
    """1-hop mandatory check."""
    ok = state["in_stock"]
    return {
        "branch_results": {"inventory": "ok" if ok else "out_of_stock"},
        "notes": [] if ok else ["Item out of stock"],
        "trace": ["check_inventory"],
    }


def screen_fraud(state: OrderState) -> dict[str, object]:
    """Hop 1 of the optional 2-hop fraud verification branch."""
    flagged = state["amount"] > 1000 and state["country"] != "US"
    return {
        "raw_fraud_flag": flagged,
        "trace": ["screen_fraud"],
    }


def enrich_risk_profile(state: OrderState) -> dict[str, object]:
    """Hop 2 of the optional 2-hop fraud verification branch."""
    decision = "blocked" if state["raw_fraud_flag"] else "clear"
    notes = ["High-value cross-border fraud flag"] if state["raw_fraud_flag"] else []
    return {
        "branch_results": {"fraud_enriched": decision},
        "notes": notes,
        "trace": ["enrich_risk_profile"],
    }


def calculate_customs(state: OrderState) -> dict[str, object]:
    """1-hop optional check for international orders."""
    duty = round(state["amount"] * 0.08, 2)
    return {
        "branch_results": {"customs": f"duty=${duty:.2f}"},
        "trace": ["calculate_customs"],
    }


def merge_decision(state: OrderState) -> dict[str, object]:
    """Deferred merge node: runs EXACTLY ONCE after all active branches finish."""
    results = state["branch_results"]
    inv_ok = results.get("inventory") == "ok"
    fraud_ok = results.get("fraud_enriched", "clear") != "blocked"
    approved = inv_ok and fraud_ok

    ordered_checks = sorted(f"{k}={v}" for k, v in results.items())
    summary = (
        f"order={state['order_id']} approved={approved} | "
        + ", ".join(ordered_checks)
    )
    return {
        "approved": approved,
        "summary": summary,
        "trace": ["merge_decision"],
    }


def build_order_graph():
    """Compile the asymmetric branching-and-merging workflow."""
    builder = StateGraph(OrderState)
    builder.add_node("intake_order", intake_order)
    builder.add_node("check_inventory", check_inventory)
    builder.add_node("screen_fraud", screen_fraud)
    builder.add_node("enrich_risk_profile", enrich_risk_profile)
    builder.add_node("calculate_customs", calculate_customs)

    # Key design choice: defer=True waits for all active paths (including the
    # 2-hop fraud chain) while never deadlocking when optional branches are skipped.
    builder.add_node("merge_decision", merge_decision, defer=True)

    builder.add_edge(START, "intake_order")
    builder.add_conditional_edges(
        "intake_order",
        select_branches,
        ["check_inventory", "screen_fraud", "calculate_customs"],
    )

    builder.add_edge("check_inventory", "merge_decision")
    builder.add_edge("screen_fraud", "enrich_risk_profile")
    builder.add_edge("enrich_risk_profile", "merge_decision")
    builder.add_edge("calculate_customs", "merge_decision")
    builder.add_edge("merge_decision", END)
    return builder.compile()


def _make_order(order_id: str, amount: float, country: str, in_stock: bool = True) -> OrderState:
    return {
        "order_id": order_id,
        "amount": amount,
        "country": country,
        "in_stock": in_stock,
        "raw_fraud_flag": False,
        "branch_results": {},
        "notes": [],
        "trace": [],
        "approved": False,
        "summary": "",
    }


if __name__ == "__main__":
    graph = build_order_graph()

    cases = [
        ("domestic_small", _make_order("ORD-1", 100.0, "US"), True, ["inventory"]),
        ("domestic_large", _make_order("ORD-2", 800.0, "US"), True, ["fraud_enriched", "inventory"]),
        ("intl_large", _make_order("ORD-3", 1200.0, "DE"), False, ["customs", "fraud_enriched", "inventory"]),
    ]

    print("=== Branching & Merging (defer=True) Results ===")
    for label, payload, expected_approved, expected_checks in cases:
        result = graph.invoke(payload)
        merge_runs = result["trace"].count("merge_decision")
        checks = sorted(result["branch_results"].keys())
        print(f"  [{label:14s}] approved={str(result['approved']):5s} merge_runs={merge_runs} | checks={checks}")
        assert result["approved"] is expected_approved
        assert merge_runs == 1
        assert checks == expected_checks

    print("\nAll assertions passed.")
