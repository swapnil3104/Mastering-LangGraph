"""Lesson 09: Agent Supervision — Hub-and-Spoke Routing & Escalation Gates.

Demonstrates supervisory oversight in LangGraph >=1.0.0:
- A central `supervisor` node delegates to `billing_worker` and `tech_worker`
  using `Command[Literal[...]]`.
- Deterministic policy gate routes high-risk refunds (>= $500) directly to
  `escalation` without executing any worker.
- Bounded `max_delegations` prevents ping-pong loops.
- Append-only `audit_log` records every routing decision.

Runs completely offline with zero API keys or network access.
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command


REFUND_AUTO_LIMIT = 500


# ---------------------------------------------------------------------------
# State schema
# ---------------------------------------------------------------------------
class SupervisorState(TypedDict):
    """Shared oversight state linking supervisor, specialists, and audit log."""

    request: str
    refund_amount: int
    delegations: int
    max_delegations: int
    completed_workers: Annotated[list[str], operator.add]
    worker_outputs: Annotated[list[str], operator.add]
    audit_log: Annotated[list[str], operator.add]
    status: str
    final_response: str


# ---------------------------------------------------------------------------
# Supervisor, Workers, and Escalation Gate
# ---------------------------------------------------------------------------
def supervisor_node(
    state: SupervisorState,
) -> Command[Literal["billing_worker", "tech_worker", "escalation", "__end__"]]:
    """Enforce deterministic policy checks, budget caps, and worker routing."""
    req = state["request"].lower()
    done = set(state["completed_workers"])

    # 1. Deterministic high-risk policy gate (never rely on prompts alone!).
    if state["refund_amount"] >= REFUND_AUTO_LIMIT:
        reason = f"amount_{state['refund_amount']}>={REFUND_AUTO_LIMIT}"
        return Command(
            update={"audit_log": [f"supervisor->escalation:{reason}"]},
            goto="escalation",
        )

    # 2. Check remaining required specialist domains.
    needs_tech = any(k in req for k in ("500", "outage", "error", "login"))
    needs_billing = state["refund_amount"] > 0 or any(
        k in req for k in ("refund", "billing", "credit")
    )

    if state["delegations"] >= state["max_delegations"]:
        summary = " | ".join(state["worker_outputs"]) or "No workers completed."
        return Command(
            update={
                "status": "max_delegations_reached",
                "final_response": summary,
                "audit_log": ["supervisor->END:max_delegations"],
            },
            goto=END,
        )

    if needs_tech and "tech_worker" not in done:
        return Command(
            update={
                "delegations": state["delegations"] + 1,
                "audit_log": ["supervisor->tech_worker"],
            },
            goto="tech_worker",
        )

    if needs_billing and "billing_worker" not in done:
        return Command(
            update={
                "delegations": state["delegations"] + 1,
                "audit_log": ["supervisor->billing_worker"],
            },
            goto="billing_worker",
        )

    # 3. All required specialists completed -> finalize.
    summary = " | ".join(state["worker_outputs"]) or "Request required no specialist."
    return Command(
        update={
            "status": "resolved",
            "final_response": summary,
            "audit_log": ["supervisor->END:resolved"],
        },
        goto=END,
    )


def billing_worker_node(state: SupervisorState) -> dict[str, Any]:
    """Handle low-risk billing refunds and credits."""
    amt = state["refund_amount"]
    msg = (
        f"Billing handled: Approved automated refund of ${amt}."
        if amt > 0
        else "Billing handled: Reviewed account invoice."
    )
    return {
        "completed_workers": ["billing_worker"],
        "worker_outputs": [msg],
        "audit_log": ["billing_worker:done"],
    }


def tech_worker_node(state: SupervisorState) -> dict[str, Any]:
    """Handle technical incident triage."""
    msg = "Tech handled: Restarted auth cache and verified HTTP 200."
    return {
        "completed_workers": ["tech_worker"],
        "worker_outputs": [msg],
        "audit_log": ["tech_worker:done"],
    }


def escalation_node(state: SupervisorState) -> dict[str, Any]:
    """Safely hold high-risk actions for human approval."""
    amt = state["refund_amount"]
    msg = (
        f"Escalated for human approval: refund amount ${amt} "
        f"exceeds automated limit (${REFUND_AUTO_LIMIT})."
    )
    return {
        "status": "awaiting_human_approval",
        "final_response": msg,
        "audit_log": ["escalation:queued"],
    }


def build_supervision_graph() -> Any:
    """Compile the hub-and-spoke supervision graph."""
    builder = StateGraph(SupervisorState)
    builder.add_node("supervisor", supervisor_node)
    builder.add_node("billing_worker", billing_worker_node)
    builder.add_node("tech_worker", tech_worker_node)
    builder.add_node("escalation", escalation_node)

    builder.add_edge(START, "supervisor")
    # Every worker returns control back to the supervisor.
    builder.add_edge("billing_worker", "supervisor")
    builder.add_edge("tech_worker", "supervisor")
    builder.add_edge("escalation", END)
    return builder.compile()


def _initial_state(request: str, refund_amount: int) -> SupervisorState:
    return {
        "request": request,
        "refund_amount": refund_amount,
        "delegations": 0,
        "max_delegations": 4,
        "completed_workers": [],
        "worker_outputs": [],
        "audit_log": [],
        "status": "",
        "final_response": "",
    }


def main() -> None:
    """Test low-risk, multi-domain, and high-risk supervision scenarios offline."""
    graph = build_supervision_graph()

    print("=== 1. Low-Risk Billing Request ($45) ===")
    r1 = graph.invoke(
        _initial_state("Please issue a billing refund.", refund_amount=45),
        config={"recursion_limit": 15},
    )
    print(f"Status: {r1['status']} | Delegations: {r1['delegations']}")
    print("Audit:", r1["audit_log"])
    print("Final:", r1["final_response"])
    assert r1["status"] == "resolved"
    assert r1["delegations"] == 1
    assert "$45" in r1["final_response"]

    print("\n=== 2. Multi-Domain Request (tech + billing $20) ===")
    r2 = graph.invoke(
        _initial_state("Login returns HTTP 500 error; issue $20 credit.", refund_amount=20),
        config={"recursion_limit": 15},
    )
    print(f"Status: {r2['status']} | Delegations: {r2['delegations']}")
    print("Audit:", r2["audit_log"])
    print("Final:", r2["final_response"])
    assert r2["status"] == "resolved"
    assert r2["delegations"] == 2
    assert set(r2["completed_workers"]) == {"tech_worker", "billing_worker"}

    print("\n=== 3. High-Risk Refund ($750) ===")
    r3 = graph.invoke(
        _initial_state("Duplicate billing charge, refund $750.", refund_amount=750),
        config={"recursion_limit": 15},
    )
    print(f"Status: {r3['status']} | Delegations: {r3['delegations']}")
    print("Audit:", r3["audit_log"])
    print("Final:", r3["final_response"])
    assert r3["status"] == "awaiting_human_approval"
    assert r3["delegations"] == 0
    assert r3["completed_workers"] == []

    print("\nAll assertions passed.")


if __name__ == "__main__":
    main()
