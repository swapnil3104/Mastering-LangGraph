"""Runnable offline Agent Handoffs example (langgraph >= 1.0.0).

Demonstrates safe, atomic multi-agent handoffs with zero API keys:
    1. Warm handoffs carrying structured HandoffRecord briefs.
    2. Protocol hygiene: paired tool_call / tool_result entries verified offline.
    3. Immutable call-and-return semantics using return_stack (push / pop).
    4. Hard max_handoffs budget guard routing to a graceful fallback node.
"""

from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command


class HandoffRecord(TypedDict):
    """Structured metadata describing a single agent-to-agent handoff."""

    from_agent: str
    to_agent: str
    reason: str
    summary: str
    step: int


class SimMessage(TypedDict):
    """Lightweight offline message capturing tool_call / tool_response pairing."""

    role: Literal["user", "assistant", "tool"]
    content: str
    tool_call_id: str | None


class HandoffState(TypedDict):
    """State tracking warm handoffs, protocol messages, and call-and-return stack."""

    request: str
    active_agent: str
    return_stack: list[str]
    policy_verified: bool
    policy_approved: bool
    handoff_count: int
    max_handoffs: int
    handoff_log: Annotated[list[HandoffRecord], operator.add]
    messages: Annotated[list[SimMessage], operator.add]
    final_answer: str
    trace: Annotated[list[str], operator.add]


def check_unmatched_tool_calls(messages: list[SimMessage]) -> list[str]:
    """Return any assistant tool_call_ids missing a matching tool response."""
    requested = {
        m["tool_call_id"]
        for m in messages
        if m["role"] == "assistant" and m["tool_call_id"] is not None
    }
    responded = {
        m["tool_call_id"]
        for m in messages
        if m["role"] == "tool" and m["tool_call_id"] is not None
    }
    return sorted(requested - responded)


def _perform_handoff(
    state: HandoffState,
    sender: str,
    target: Literal["billing", "policy_verifier", "fallback"],
    reason: str,
    summary: str,
    push_return: bool = False,
    pop_return: bool = False,
) -> Command[Literal["billing", "policy_verifier", "fallback"]]:
    """Shared helper enforcing handoff budget, pairing hygiene, and immutability."""
    if target != "fallback" and state["handoff_count"] >= state["max_handoffs"]:
        return Command(
            update={
                "trace": [f"{sender}:handoff_cap->fallback"],
                "messages": [
                    {
                        "role": "assistant",
                        "content": f"Handoff cap reached before transferring to {target}.",
                        "tool_call_id": None,
                    }
                ],
            },
            goto="fallback",
        )

    new_stack = list(state["return_stack"])
    if push_return:
        new_stack = [*new_stack, sender]
    elif pop_return and new_stack:
        new_stack = new_stack[:-1]

    step = state["handoff_count"] + 1
    call_id = f"call_handoff_{step}"
    record: HandoffRecord = {
        "from_agent": sender,
        "to_agent": target,
        "reason": reason,
        "summary": summary,
        "step": step,
    }
    tag = "(push)" if push_return else "(pop)" if pop_return else ""
    return Command(
        update={
            "active_agent": target,
            "return_stack": new_stack,
            "handoff_count": step,
            "handoff_log": [record],
            # Emit paired assistant tool_call + closing tool response (protocol hygiene).
            "messages": [
                {
                    "role": "assistant",
                    "content": f"Calling transfer_to_{target}({reason})",
                    "tool_call_id": call_id,
                },
                {
                    "role": "tool",
                    "content": f"Transferred to {target}. Summary: {summary}",
                    "tool_call_id": call_id,
                },
            ],
            "trace": [f"{sender}->{target}{tag}"],
        },
        goto=target,
    )


def intake_node(
    state: HandoffState,
) -> Command[Literal["billing", "policy_verifier", "fallback"]]:
    """Entry agent capturing intent and issuing a warm handoff to billing."""
    return _perform_handoff(
        state=state,
        sender="intake",
        target="billing",
        reason="duplicate_charge",
        summary="Customer reports duplicate $49.00 charge on invoice #INV-882.",
    )


def billing_node(
    state: HandoffState,
) -> Command[Literal["billing", "policy_verifier", "fallback", "__end__"]]:
    """Handles billing; borrows policy_verifier via call-and-return stack."""
    if not state["policy_verified"]:
        return _perform_handoff(
            state=state,
            sender="billing",
            target="policy_verifier",
            reason="amount_over_25_limit",
            summary="Refund amount $49.00 exceeds autonomous billing threshold ($25).",
            push_return=True,
        )

    status = "approved" if state["policy_approved"] else "declined"
    answer = (
        f"Issued $49.00 duplicate-charge refund after policy verification ({status})."
    )
    return Command(
        update={
            "final_answer": answer,
            "trace": ["billing:resolved"],
            "messages": [{"role": "assistant", "content": answer, "tool_call_id": None}],
        },
        goto=END,
    )


def policy_verifier_node(
    state: HandoffState,
) -> Command[Literal["billing", "policy_verifier", "fallback"]]:
    """Checks refund policy and pops return_stack to hand control back to caller."""
    caller = state["return_stack"][-1] if state["return_stack"] else "billing"
    target: Literal["billing", "policy_verifier", "fallback"] = (
        "billing" if caller == "billing" else "fallback"
    )
    cmd = _perform_handoff(
        state=state,
        sender="policy_verifier",
        target=target,
        reason="verification_complete",
        summary="Confirmed duplicate charge exception applies; refund approved.",
        pop_return=True,
    )
    update = dict(cmd.update or {})
    if cmd.goto != "fallback":
        update["policy_verified"] = True
        update["policy_approved"] = True
    return Command(update=update, goto=cmd.goto)


def fallback_node(state: HandoffState) -> dict[str, object]:
    """Graceful escalation when handoff budget is exhausted."""
    return {
        "final_answer": "Escalated to human supervisor: handoff budget exhausted.",
        "trace": ["fallback:escalated"],
    }


def build_handoff_graph():
    builder = StateGraph(HandoffState)
    builder.add_node("intake", intake_node)
    builder.add_node("billing", billing_node)
    builder.add_node("policy_verifier", policy_verifier_node)
    builder.add_node("fallback", fallback_node)
    builder.add_edge(START, "intake")
    builder.add_edge("fallback", END)
    return builder.compile()


def _initial_state(max_handoffs: int = 5) -> HandoffState:
    return {
        "request": "I was charged $49 twice on #INV-882.",
        "active_agent": "intake",
        "return_stack": [],
        "policy_verified": False,
        "policy_approved": False,
        "handoff_count": 0,
        "max_handoffs": max_handoffs,
        "handoff_log": [],
        "messages": [
            {
                "role": "user",
                "content": "I was charged $49 twice on #INV-882.",
                "tool_call_id": None,
            }
        ],
        "final_answer": "",
        "trace": [],
    }


def main() -> None:
    """Validate warm handoffs, call-and-return stack, hygiene, and budget cap."""
    graph = build_handoff_graph()

    res = graph.invoke(_initial_state(max_handoffs=5), config={"recursion_limit": 12})
    assert res["return_stack"] == []
    assert res["policy_verified"] is True
    assert res["policy_approved"] is True
    assert res["handoff_count"] == 3
    assert len(res["handoff_log"]) == 3
    assert check_unmatched_tool_calls(res["messages"]) == []
    assert res["trace"] == [
        "intake->billing",
        "billing->policy_verifier(push)",
        "policy_verifier->billing(pop)",
        "billing:resolved",
    ]

    capped = graph.invoke(_initial_state(max_handoffs=1), config={"recursion_limit": 12})
    assert capped["trace"][-1] == "fallback:escalated"
    assert "handoff budget exhausted" in capped["final_answer"]

    print("=== Agent Handoffs Demo (Offline) ===")
    print("Handoff trace:", " -> ".join(res["trace"]))
    print("Handoff audit records:", len(res["handoff_log"]))
    print("Unmatched tool_call_ids:", check_unmatched_tool_calls(res["messages"]))
    print("Final answer:", res["final_answer"])
    print("\nBudget-cap demo trace:", " -> ".join(capped["trace"]))
    print("\nAll assertions passed.")


if __name__ == "__main__":
    main()
