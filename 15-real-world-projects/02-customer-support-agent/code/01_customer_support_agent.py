"""Offline-runnable Customer Support Agent capstone using LangGraph >= 1.0.0.

Demonstrates:
- Deterministic PII redaction before routing.
- Immutable tenant policy thresholds via ``context_schema`` and ``Runtime``.
- Dynamic update + routing via ``Command(goto=..., update=...)``.
- Durable human-in-the-loop approval via ``interrupt()`` and ``Command(resume=...)``.
- Idempotent refund execution isolated *after* human approval.

No API keys or network access required.
Run:
    pip install "langgraph>=1.0.0"
    python 15-real-world-projects/02-customer-support-agent/code/01_customer_support_agent.py
"""

from __future__ import annotations

import hashlib
import operator
import re
from dataclasses import dataclass
from typing import Annotated, Any, Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.types import Command, interrupt

IntentType = Literal["policy_faq", "order_status", "refund_request", "unknown"]
ApprovalStatus = Literal["not_required", "pending", "approved", "rejected"]


@dataclass(frozen=True)
class SupportContext:
    """Immutable per-invocation tenant configuration."""

    tenant_name: str
    auto_refund_limit: float = 50.0


class SupportState(TypedDict):
    user_id: str
    raw_message: str
    sanitized_message: str
    pii_redacted_types: list[str]
    intent: IntentType
    order_id: str
    order_record: dict[str, Any]
    refund_amount: float
    approval_status: ApprovalStatus
    reviewer: str
    refund_tx_id: str | None
    ticket_id: str | None
    response: str
    audit_log: Annotated[list[str], operator.add]


ORDERS: dict[str, dict[str, Any]] = {
    "ORD-1001": {"amount": 35.0, "status": "delivered", "refundable": True},
    "ORD-1002": {"amount": 120.0, "status": "delivered", "refundable": True},
    "ORD-1003": {"amount": 80.0, "status": "final_sale", "refundable": False},
}

POLICY_KB: dict[str, str] = {
    "return": "Eligible items may be returned within 30 days of delivery for a full refund.",
    "shipping": "Standard shipping arrives in 3–5 business days; express takes 1–2 business days.",
}

EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
CARD_RE = re.compile(r"\b(?:\d[ -]?){13,19}\b")
PHONE_RE = re.compile(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b")
ORDER_ID_RE = re.compile(r"\b(ORD-\d+)\b", re.IGNORECASE)


def redact_pii(state: SupportState) -> dict[str, Any]:
    """Scrub emails, card numbers, and phone numbers prior to routing."""
    text = state["raw_message"]
    redacted: list[str] = []

    if EMAIL_RE.search(text):
        text = EMAIL_RE.sub("[EMAIL_REDACTED]", text)
        redacted.append("email")
    if CARD_RE.search(text):
        text = CARD_RE.sub("[CARD_REDACTED]", text)
        redacted.append("card")
    if PHONE_RE.search(text):
        text = PHONE_RE.sub("[PHONE_REDACTED]", text)
        redacted.append("phone")

    return {
        "sanitized_message": text,
        "pii_redacted_types": redacted,
        "audit_log": [f"redact_pii: redacted={redacted}"],
    }


def classify_intent(
    state: SupportState,
) -> Command[Literal["answer_policy", "lookup_order", "prepare_refund", "escalate_ticket"]]:
    """Classify customer intent and extract order ID using deterministic rules."""
    msg = state["sanitized_message"].lower()
    order_match = ORDER_ID_RE.search(state["sanitized_message"])
    order_id = order_match.group(1).upper() if order_match else ""

    if "refund" in msg and order_id:
        intent: IntentType = "refund_request"
        goto = "prepare_refund"
    elif any(k in msg for k in ("status", "where is", "track")) and order_id:
        intent = "order_status"
        goto = "lookup_order"
    elif any(k in msg for k in ("return policy", "shipping", "policy")):
        intent = "policy_faq"
        goto = "answer_policy"
    else:
        intent = "unknown"
        goto = "escalate_ticket"

    return Command(
        goto=goto,
        update={
            "intent": intent,
            "order_id": order_id,
            "audit_log": [f"classify_intent: intent={intent} order_id={order_id or 'none'}"],
        },
    )


def answer_policy(state: SupportState) -> dict[str, Any]:
    """Return a concise policy answer from the mock knowledge base."""
    msg = state["sanitized_message"].lower()
    answer = POLICY_KB["shipping"] if "shipping" in msg else POLICY_KB["return"]
    return {
        "response": answer,
        "audit_log": ["answer_policy: answered from POLICY_KB"],
    }


def lookup_order(state: SupportState) -> dict[str, Any]:
    """Fetch order status from the authoritative order store."""
    order = ORDERS.get(state["order_id"])
    if not order:
        return {
            "order_record": {},
            "response": f"Order {state['order_id']} was not found.",
            "audit_log": [f"lookup_order: {state['order_id']} missing"],
        }
    return {
        "order_record": order,
        "response": f"Order {state['order_id']} status is '{order['status']}' (${order['amount']:.2f}).",
        "audit_log": [f"lookup_order: {state['order_id']} status={order['status']}"],
    }


def prepare_refund(
    state: SupportState,
    runtime: Runtime[SupportContext],
) -> Command[Literal["execute_refund", "refund_approval_gate", "escalate_ticket"]]:
    """Validate eligibility against backend record and immutable tenant threshold."""
    order = ORDERS.get(state["order_id"])
    if not order or not order["refundable"]:
        return Command(
            goto="escalate_ticket",
            update={
                "order_record": order or {},
                "approval_status": "rejected",
                "audit_log": [f"prepare_refund: {state['order_id']} ineligible for auto-refund"],
            },
        )

    amount = float(order["amount"])
    limit = runtime.context.auto_refund_limit
    if amount <= limit:
        return Command(
            goto="execute_refund",
            update={
                "order_record": order,
                "refund_amount": amount,
                "approval_status": "not_required",
                "audit_log": [f"prepare_refund: ${amount:.2f} <= ${limit:.2f} auto-approved"],
            },
        )

    return Command(
        goto="refund_approval_gate",
        update={
            "order_record": order,
            "refund_amount": amount,
            "approval_status": "pending",
            "audit_log": [f"prepare_refund: ${amount:.2f} > ${limit:.2f} requires manager approval"],
        },
    )


def refund_approval_gate(
    state: SupportState,
    runtime: Runtime[SupportContext],
) -> Command[Literal["execute_refund", "escalate_ticket"]]:
    """Pause execution for human manager approval on high-value refunds."""
    # NOTE: No side effects before interrupt() because the node re-runs on resume.
    decision = interrupt(
        {
            "type": "refund_approval",
            "order_id": state["order_id"],
            "amount": state["refund_amount"],
            "limit": runtime.context.auto_refund_limit,
            "tenant": runtime.context.tenant_name,
        }
    )
    reviewer = str(decision.get("reviewer", "unknown"))
    if decision.get("approved") is True:
        return Command(
            goto="execute_refund",
            update={
                "approval_status": "approved",
                "reviewer": reviewer,
                "audit_log": [f"refund_approval_gate: approved by {reviewer}"],
            },
        )

    return Command(
        goto="escalate_ticket",
        update={
            "approval_status": "rejected",
            "reviewer": reviewer,
            "audit_log": [f"refund_approval_gate: rejected by {reviewer}"],
        },
    )


def execute_refund(state: SupportState) -> dict[str, Any]:
    """Issue a deterministic idempotent refund transaction ID."""
    seed = f"{state['order_id']}:{state['refund_amount']:.2f}".encode("utf-8")
    tx_id = "REF-" + hashlib.sha256(seed).hexdigest()[:8].upper()
    return {
        "refund_tx_id": tx_id,
        "response": (
            f"Your refund of ${state['refund_amount']:.2f} for {state['order_id']} "
            f"has been processed (transaction {tx_id})."
        ),
        "audit_log": [f"execute_refund: issued {tx_id}"],
    }


def escalate_ticket(state: SupportState) -> dict[str, Any]:
    """Create a human support ticket when request is ineligible, rejected, or unknown."""
    ticket_id = f"TKT-{state['order_id'] or 'GENERAL'}"
    return {
        "ticket_id": ticket_id,
        "response": (
            f"We escalated your request to a support specialist under ticket {ticket_id}."
        ),
        "audit_log": [f"escalate_ticket: opened {ticket_id}"],
    }


def build_support_graph() -> Any:
    """Compile the Customer Support Agent with checkpointer and context schema."""
    builder = StateGraph(SupportState, context_schema=SupportContext)
    builder.add_node("redact_pii", redact_pii)
    builder.add_node("classify_intent", classify_intent)
    builder.add_node("answer_policy", answer_policy)
    builder.add_node("lookup_order", lookup_order)
    builder.add_node("prepare_refund", prepare_refund)
    builder.add_node("refund_approval_gate", refund_approval_gate)
    builder.add_node("execute_refund", execute_refund)
    builder.add_node("escalate_ticket", escalate_ticket)

    builder.add_edge(START, "redact_pii")
    builder.add_edge("redact_pii", "classify_intent")
    builder.add_edge("answer_policy", END)
    builder.add_edge("lookup_order", END)
    builder.add_edge("execute_refund", END)
    builder.add_edge("escalate_ticket", END)

    return builder.compile(checkpointer=InMemorySaver())


def make_input(user_id: str, message: str) -> SupportState:
    return {
        "user_id": user_id,
        "raw_message": message,
        "sanitized_message": "",
        "pii_redacted_types": [],
        "intent": "unknown",
        "order_id": "",
        "order_record": {},
        "refund_amount": 0.0,
        "approval_status": "not_required",
        "reviewer": "",
        "refund_tx_id": None,
        "ticket_id": None,
        "response": "",
        "audit_log": [],
    }


def main() -> None:
    graph = build_support_graph()
    ctx = SupportContext(tenant_name="AcmeShop", auto_refund_limit=50.0)

    # Scenario 1: Low-value refund with embedded PII -> auto-approved, PII masked.
    cfg1 = {"configurable": {"thread_id": "support-001"}}
    res1 = graph.invoke(
        make_input("u-1", "Please refund ORD-1001. Contact me@example.com or card 4111 2222 3333 4444."),
        config=cfg1,
        context=ctx,
    )
    print(f"[Scenario 1] Auto-refund: status={res1['approval_status']} tx={res1['refund_tx_id']} pii={res1['pii_redacted_types']}")
    assert res1["approval_status"] == "not_required"
    assert res1["refund_tx_id"] is not None
    assert "me@example.com" not in res1["sanitized_message"]
    assert "4111 2222 3333 4444" not in res1["sanitized_message"]
    assert set(res1["pii_redacted_types"]) == {"email", "card"}

    # Scenario 2: High-value refund -> interrupts, then manager approves.
    cfg2 = {"configurable": {"thread_id": "support-002"}}
    paused2 = graph.invoke(make_input("u-2", "I need a refund for ORD-1002 please."), config=cfg2, context=ctx)
    assert "__interrupt__" in paused2 and paused2["__interrupt__"], "Expected HITL interrupt"
    payload = paused2["__interrupt__"][0].value
    print(f"[Scenario 2] Interrupted payload: {payload}")
    assert payload["order_id"] == "ORD-1002" and payload["amount"] == 120.0

    res2 = graph.invoke(
        Command(resume={"approved": True, "reviewer": "alice.mgr"}),
        config=cfg2,
        context=ctx,
    )
    print(f"[Scenario 2] After approval: status={res2['approval_status']} reviewer={res2['reviewer']} tx={res2['refund_tx_id']}")
    assert res2["approval_status"] == "approved"
    assert res2["reviewer"] == "alice.mgr"
    assert res2["refund_tx_id"] is not None and res2["ticket_id"] is None

    # Scenario 3: High-value refund -> interrupts, then manager rejects -> escalated ticket.
    cfg3 = {"configurable": {"thread_id": "support-003"}}
    paused3 = graph.invoke(make_input("u-3", "Refund ORD-1002 immediately."), config=cfg3, context=ctx)
    assert "__interrupt__" in paused3
    res3 = graph.invoke(
        Command(resume={"approved": False, "reviewer": "bob.mgr"}),
        config=cfg3,
        context=ctx,
    )
    print(f"[Scenario 3] After rejection: status={res3['approval_status']} reviewer={res3['reviewer']} ticket={res3['ticket_id']} tx={res3['refund_tx_id']}")
    assert res3["approval_status"] == "rejected"
    assert res3["refund_tx_id"] is None
    assert res3["ticket_id"] == "TKT-ORD-1002"

    print("All assertions passed.")


if __name__ == "__main__":
    main()
