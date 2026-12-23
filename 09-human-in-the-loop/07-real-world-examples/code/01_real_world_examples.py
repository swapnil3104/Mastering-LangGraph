"""Offline Capstone: Real-World Customer Refund & Escalation Pipeline (langgraph>=1.0.0).

Combines all Module 09 HITL patterns in one cohesive, auditable graph:
- Standardized interrupt envelope schema (``type``, ``ticket_id``, ``prompt``, ``allowed_actions``).
- Bounded multi-turn clarification loop when required claim data is missing.
- Risk-tiered auto-approval (<= $50) vs specialist review (> $50).
- Approve / edit (with bounds validation & preserved original amount) / reject decisions.
- Isolated idempotent external ledger node (guaranteed single payout even under replay).
- Append-only audit log across the full lifecycle.

No API keys or network access required.
"""

from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

AUTO_APPROVE_LIMIT = 50.0
MAX_REFUND_LIMIT = 1000.0
MAX_CLARIFICATIONS = 2


class IdempotentLedger:
    """Simulated external payment ledger guaranteeing single payout per idempotency key."""

    def __init__(self) -> None:
        self._records: dict[str, dict] = {}

    def issue_refund(
        self, idempotency_key: str, order_id: str, amount: float
    ) -> tuple[dict, bool]:
        if idempotency_key in self._records:
            return self._records[idempotency_key], False
        tx = {
            "tx_id": f"TX-{idempotency_key}",
            "order_id": order_id,
            "amount": amount,
        }
        self._records[idempotency_key] = tx
        return tx, True

    @property
    def count(self) -> int:
        return len(self._records)


LEDGER = IdempotentLedger()


class RefundState(TypedDict):
    """State for the tiered customer refund & escalation workflow."""

    ticket_id: str
    order_id: str
    reason: str
    requested_amount: float
    approved_amount: float
    clarification_attempts: int
    missing_fields: list[str]
    status: str
    tx_id: str
    audit_log: Annotated[list[str], operator.add]


def intake_check(
    state: RefundState,
) -> Command[Literal["clarify_request", "risk_triage", "close_rejected"]]:
    """Validate mandatory claim fields before risk triage."""
    missing: list[str] = []
    if not state["order_id"].strip():
        missing.append("order_id")
    if not state["reason"].strip():
        missing.append("reason")

    if not missing:
        return Command(
            goto="risk_triage",
            update={
                "missing_fields": [],
                "audit_log": [f"{state['ticket_id']}: intake complete"],
            },
        )

    if state["clarification_attempts"] >= MAX_CLARIFICATIONS:
        return Command(
            goto="close_rejected",
            update={
                "missing_fields": missing,
                "status": "escalated_incomplete",
                "audit_log": [
                    f"{state['ticket_id']}: max clarifications ({MAX_CLARIFICATIONS}) reached"
                ],
            },
        )

    return Command(
        goto="clarify_request",
        update={
            "missing_fields": missing,
            "audit_log": [f"{state['ticket_id']}: missing fields {missing}"],
        },
    )


def clarify_request(state: RefundState) -> dict:
    """Pause with a standardized clarification envelope for missing details."""
    response = interrupt(
        {
            "type": "clarification",
            "ticket_id": state["ticket_id"],
            "prompt": f"Please provide missing field(s): {', '.join(state['missing_fields'])}.",
            "required_fields": state["missing_fields"],
            "allowed_actions": ["submit"],
            "context": {"requested_amount": state["requested_amount"]},
        }
    )

    updates: dict = {
        "clarification_attempts": state["clarification_attempts"] + 1,
        "audit_log": [
            f"{state['ticket_id']}: received clarification attempt "
            f"{state['clarification_attempts'] + 1}"
        ],
    }
    if "order_id" in response and str(response["order_id"]).strip():
        updates["order_id"] = str(response["order_id"]).strip()
    if "reason" in response and str(response["reason"]).strip():
        updates["reason"] = str(response["reason"]).strip()
    return updates


def risk_triage(
    state: RefundState,
) -> Command[Literal["execute_refund", "specialist_review"]]:
    """Auto-approve low-risk refunds; gate higher amounts behind human review."""
    amount = state["requested_amount"]
    if 0 < amount <= AUTO_APPROVE_LIMIT:
        return Command(
            goto="execute_refund",
            update={
                "approved_amount": amount,
                "status": "approved",
                "audit_log": [
                    f"{state['ticket_id']}: auto-approved ${amount:.2f} "
                    f"(<= ${AUTO_APPROVE_LIMIT:.2f})"
                ],
            },
        )

    return Command(
        goto="specialist_review",
        update={
            "audit_log": [
                f"{state['ticket_id']}: routed ${amount:.2f} to specialist review"
            ],
        },
    )


def specialist_review(
    state: RefundState,
) -> Command[Literal["execute_refund", "close_rejected"]]:
    """Pause with a standardized approval envelope supporting approve, edit, and reject."""
    decision = interrupt(
        {
            "type": "approval",
            "ticket_id": state["ticket_id"],
            "prompt": "Review refund claim and choose approve, edit, or reject.",
            "allowed_actions": ["approve", "edit", "reject"],
            "context": {
                "order_id": state["order_id"],
                "reason": state["reason"],
                "requested_amount": state["requested_amount"],
                "max_refund_limit": MAX_REFUND_LIMIT,
            },
        }
    )

    action = str(decision.get("action", "")).strip().lower()
    reviewer = str(decision.get("reviewer", "unknown"))

    if action == "approve":
        amt = state["requested_amount"]
        if amt <= 0 or amt > MAX_REFUND_LIMIT:
            raise ValueError(f"Refund amount {amt} exceeds policy limit {MAX_REFUND_LIMIT}.")
        return Command(
            goto="execute_refund",
            update={
                "approved_amount": amt,
                "status": "approved",
                "audit_log": [f"{state['ticket_id']}: approved ${amt:.2f} by {reviewer}"],
            },
        )

    if action == "edit":
        new_amt = float(decision.get("approved_amount", 0))
        if new_amt <= 0 or new_amt > MAX_REFUND_LIMIT:
            raise ValueError(
                f"Edited amount {new_amt} must be between 0 and {MAX_REFUND_LIMIT}."
            )
        note = str(decision.get("note", "Adjusted per policy"))
        return Command(
            goto="execute_refund",
            update={
                "approved_amount": new_amt,
                "status": "approved",
                "audit_log": [
                    f"{state['ticket_id']}: edited ${state['requested_amount']:.2f} -> "
                    f"${new_amt:.2f} by {reviewer} ({note})"
                ],
            },
        )

    if action == "reject":
        note = str(decision.get("note", "Policy ineligible"))
        return Command(
            goto="close_rejected",
            update={
                "approved_amount": 0.0,
                "status": "rejected",
                "audit_log": [f"{state['ticket_id']}: rejected by {reviewer} ({note})"],
            },
        )

    raise ValueError(f"Unsupported specialist action: {action!r}")


def execute_refund(state: RefundState) -> dict:
    """Isolated, idempotent side-effect node executing the approved refund."""
    idempotency_key = f"refund:{state['ticket_id']}"
    tx, created_new = LEDGER.issue_refund(
        idempotency_key=idempotency_key,
        order_id=state["order_id"],
        amount=state["approved_amount"],
    )
    tag = "issued" if created_new else "reused existing"
    return {
        "status": "refunded",
        "tx_id": tx["tx_id"],
        "audit_log": [
            f"{state['ticket_id']}: {tag} payout {tx['tx_id']} for ${tx['amount']:.2f}"
        ],
    }


def close_rejected(state: RefundState) -> dict:
    """Terminal node for rejected or escalated-incomplete claims (zero payout)."""
    return {
        "tx_id": "",
        "audit_log": [f"{state['ticket_id']}: closed ({state['status']}) without payout"],
    }


def build_refund_pipeline(checkpointer: InMemorySaver):
    """Compile the end-to-end HITL refund & escalation pipeline."""
    builder = StateGraph(RefundState)
    builder.add_node("intake_check", intake_check)
    builder.add_node("clarify_request", clarify_request)
    builder.add_node("risk_triage", risk_triage)
    builder.add_node("specialist_review", specialist_review)
    builder.add_node("execute_refund", execute_refund)
    builder.add_node("close_rejected", close_rejected)

    builder.add_edge(START, "intake_check")
    builder.add_edge("clarify_request", "intake_check")
    builder.add_edge("execute_refund", END)
    builder.add_edge("close_rejected", END)

    return builder.compile(checkpointer=checkpointer)


def make_claim(
    ticket_id: str,
    order_id: str,
    reason: str,
    requested_amount: float,
) -> RefundState:
    return {
        "ticket_id": ticket_id,
        "order_id": order_id,
        "reason": reason,
        "requested_amount": requested_amount,
        "approved_amount": 0.0,
        "clarification_attempts": 0,
        "missing_fields": [],
        "status": "new",
        "tx_id": "",
        "audit_log": [],
    }


if __name__ == "__main__":
    LEDGER = IdempotentLedger()
    checkpointer = InMemorySaver()
    graph = build_refund_pipeline(checkpointer)

    print("=== Scenario 1: Complete low-value claim (auto-approved) ===")
    cfg1 = {"configurable": {"thread_id": "tkt-101"}}
    res1 = graph.invoke(make_claim("TKT-101", "ORD-501", "Late delivery", 35.0), cfg1)
    assert "__interrupt__" not in res1
    assert res1["status"] == "refunded"
    assert res1["approved_amount"] == 35.0
    assert res1["tx_id"] == "TX-refund:TKT-101"
    print(
        f"Status: {res1['status']} | Approved: ${res1['approved_amount']:.2f} | "
        f"Tx: {res1['tx_id']}"
    )

    print("\n=== Scenario 2: Missing order_id -> Clarify -> Edit -> Approve ===")
    cfg2 = {"configurable": {"thread_id": "tkt-202"}}
    p_clarify = graph.invoke(
        make_claim("TKT-202", "", "Damaged box", 240.0), cfg2
    )
    assert "__interrupt__" in p_clarify
    env1 = p_clarify["__interrupt__"][0].value
    assert env1["type"] == "clarification"
    assert env1["required_fields"] == ["order_id"]
    print(f"Interrupt 1 ({env1['type']}): missing={env1['required_fields']}")

    p_review = graph.invoke(Command(resume={"order_id": "ORD-889"}), cfg2)
    assert "__interrupt__" in p_review
    env2 = p_review["__interrupt__"][0].value
    assert env2["type"] == "approval"
    assert env2["context"]["order_id"] == "ORD-889"
    print(
        f"Interrupt 2 ({env2['type']}): order_id={env2['context']['order_id']} | "
        f"amount=${env2['context']['requested_amount']:.2f}"
    )

    res2 = graph.invoke(
        Command(
            resume={
                "action": "edit",
                "reviewer": "specialist-maya",
                "approved_amount": 120.0,
                "note": "Partial refund per damage policy",
            }
        ),
        cfg2,
    )
    assert res2["status"] == "refunded"
    assert res2["requested_amount"] == 240.0  # Original preserved for audit
    assert res2["approved_amount"] == 120.0
    assert res2["tx_id"] == "TX-refund:TKT-202"
    print(
        f"Status: {res2['status']} | Requested: ${res2['requested_amount']:.2f} | "
        f"Approved: ${res2['approved_amount']:.2f} | Tx: {res2['tx_id']}"
    )

    print("\n=== Scenario 3: High-value claim rejected ===")
    cfg3 = {"configurable": {"thread_id": "tkt-303"}}
    before_count = LEDGER.count
    graph.invoke(make_claim("TKT-303", "ORD-900", "Changed mind", 400.0), cfg3)
    res3 = graph.invoke(
        Command(
            resume={
                "action": "reject",
                "reviewer": "specialist-maya",
                "note": "Outside 30-day window",
            }
        ),
        cfg3,
    )
    assert res3["status"] == "rejected"
    assert res3["tx_id"] == ""
    assert LEDGER.count == before_count
    print(f"Status: {res3['status']} | Ledger writes added: {LEDGER.count - before_count}")

    print("\n=== Scenario 4: Idempotency check under duplicate execution ===")
    tx_again, created_new = LEDGER.issue_refund("refund:TKT-202", "ORD-889", 120.0)
    assert created_new is False
    assert tx_again["tx_id"] == "TX-refund:TKT-202"
    assert LEDGER.count == 2  # Only TKT-101 and TKT-202
    print(
        f"Duplicate ledger call created_new={created_new} | "
        f"tx_id={tx_again['tx_id']} | total_ledger_entries={LEDGER.count}"
    )

    print("\nAll real-world HITL assertions passed.")
