"""Runnable offline Network of Agents example (langgraph >= 1.0.0).

Implements a decentralized 3-peer customer-support mesh (billing, tech, refunds)
using direct peer-to-peer Command(goto=...) routing, sticky active_agent entry,
reusable ping-pong edge detection, max_hops budgeting, and a fallback node.

Zero API keys or network calls are required.
"""

from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command


class NetworkState(TypedDict):
    """Shared blackboard state passed across peer agents."""

    request: str
    active_agent: str
    hop_count: int
    max_hops: int
    edges_taken: Annotated[list[str], operator.add]
    notes: Annotated[list[str], operator.add]
    escalation_reason: str
    final_answer: str
    trace: Annotated[list[str], operator.add]


def guard_transfer(state: NetworkState, sender: str, target: str) -> tuple[bool, str]:
    """Centralized loop and budget guard shared by all peer agents."""
    if state["hop_count"] >= state["max_hops"]:
        return False, f"max_hops ({state['max_hops']}) reached"
    reverse_edge = f"{target}->{sender}"
    if reverse_edge in state["edges_taken"]:
        return False, f"ping_pong detected ({reverse_edge} already taken)"
    return True, "ok"


def triage_node(
    state: NetworkState,
) -> Command[Literal["billing", "tech", "refunds"]]:
    """Sticky entry: resumes active_agent when present, otherwise triages."""
    active = state["active_agent"]
    if active in ("billing", "tech", "refunds"):
        return Command(
            update={"trace": [f"triage:sticky->{active}"]},
            goto=active,
        )

    q = state["request"].lower()
    if "refund" in q and "invoice" not in q and "502" not in q:
        target: Literal["billing", "tech", "refunds"] = "refunds"
    elif "502" in q and "plan" not in q and "refund" not in q:
        target = "tech"
    else:
        target = "billing"

    return Command(
        update={"active_agent": target, "trace": [f"triage->{target}"]},
        goto=target,
    )


def billing_peer(
    state: NetworkState,
) -> Command[Literal["tech", "refunds", "fallback", "__end__"]]:
    """Handles plans/invoices; transfers directly to tech or refunds when needed."""
    q = state["request"].lower()
    if "502" in q or "outage" in q or "pingpong" in q:
        ok, reason = guard_transfer(state, "billing", "tech")
        if not ok:
            return Command(
                update={
                    "escalation_reason": reason,
                    "trace": [f"billing:blocked:{reason}"],
                },
                goto="fallback",
            )
        return Command(
            update={
                "active_agent": "tech",
                "hop_count": state["hop_count"] + 1,
                "edges_taken": ["billing->tech"],
                "notes": ["billing:active_pro_plan"],
                "trace": ["billing->tech"],
            },
            goto="tech",
        )

    return Command(
        update={
            "active_agent": "billing",
            "final_answer": "Billing resolved: invoice confirmed on Pro plan.",
            "trace": ["billing:done"],
        },
        goto=END,
    )


def tech_peer(
    state: NetworkState,
) -> Command[Literal["billing", "refunds", "fallback", "__end__"]]:
    """Diagnoses outages; hands off to refunds for SLA credit or billing if needed."""
    q = state["request"].lower()
    if "pingpong" in q:
        # Deliberately attempts to bounce back to billing to test ping-pong guard.
        ok, reason = guard_transfer(state, "tech", "billing")
        if not ok:
            return Command(
                update={
                    "escalation_reason": reason,
                    "trace": [f"tech:blocked:{reason}"],
                },
                goto="fallback",
            )
        return Command(
            update={
                "active_agent": "billing",
                "hop_count": state["hop_count"] + 1,
                "edges_taken": ["tech->billing"],
                "trace": ["tech->billing"],
            },
            goto="billing",
        )

    if "refund" in q:
        ok, reason = guard_transfer(state, "tech", "refunds")
        if not ok:
            return Command(
                update={
                    "escalation_reason": reason,
                    "trace": [f"tech:blocked:{reason}"],
                },
                goto="fallback",
            )
        return Command(
            update={
                "active_agent": "refunds",
                "hop_count": state["hop_count"] + 1,
                "edges_taken": ["tech->refunds"],
                "notes": ["tech:confirmed_api_outage_502"],
                "trace": ["tech->refunds"],
            },
            goto="refunds",
        )

    return Command(
        update={
            "active_agent": "tech",
            "final_answer": "Tech resolved: API 502 root cause identified and mitigated.",
            "trace": ["tech:done"],
        },
        goto=END,
    )


def refunds_peer(
    state: NetworkState,
) -> Command[Literal["billing", "fallback", "__end__"]]:
    """Issues prorated credits using notes already gathered by prior peers."""
    outage_confirmed = any("502" in note for note in state["notes"])
    if outage_confirmed:
        answer = "Approved $45 prorated refund for confirmed API 502 outage on Pro plan."
    else:
        answer = "Refund request logged for standard 3-5 day review."
    return Command(
        update={
            "active_agent": "refunds",
            "notes": ["refunds:approved_prorated_credit"] if outage_confirmed else [],
            "final_answer": answer,
            "trace": ["refunds:done"],
        },
        goto=END,
    )


def fallback_node(state: NetworkState) -> dict[str, object]:
    """Graceful escalation terminator preventing GraphRecursionError."""
    return {
        "final_answer": f"Escalated to human queue ({state['escalation_reason']}).",
        "trace": ["fallback:escalated"],
    }


def build_network_graph():
    builder = StateGraph(NetworkState)
    builder.add_node("triage", triage_node)
    builder.add_node("billing", billing_peer)
    builder.add_node("tech", tech_peer)
    builder.add_node("refunds", refunds_peer)
    builder.add_node("fallback", fallback_node)
    builder.add_edge(START, "triage")
    builder.add_edge("fallback", END)
    return builder.compile()


def _base_state(request: str, max_hops: int = 4, active_agent: str = "") -> NetworkState:
    return {
        "request": request,
        "active_agent": active_agent,
        "hop_count": 0,
        "max_hops": max_hops,
        "edges_taken": [],
        "notes": [],
        "escalation_reason": "",
        "final_answer": "",
        "trace": [],
    }


def main() -> None:
    """Test multi-hop chain, direct resolution, ping-pong guard, and hop cap."""
    graph = build_network_graph()

    # 1. Multi-hop chain: billing -> tech -> refunds
    chain = graph.invoke(
        _base_state("Pro plan hit API 502 outage; request refund"),
        config={"recursion_limit": 12},
    )
    assert chain["hop_count"] == 2
    assert chain["trace"] == [
        "triage->billing",
        "billing->tech",
        "tech->refunds",
        "refunds:done",
    ]
    assert "$45 prorated refund" in chain["final_answer"]

    # 2. Ping-pong cycle blocked immediately on bounce-back.
    pp = graph.invoke(_base_state("pingpong test"), config={"recursion_limit": 12})
    assert "ping_pong detected" in pp["escalation_reason"]
    assert pp["trace"][-1] == "fallback:escalated"

    # 3. Hard max_hops cap triggers fallback cleanly.
    capped = graph.invoke(
        _base_state("Pro plan hit API 502 outage", max_hops=0),
        config={"recursion_limit": 12},
    )
    assert "max_hops (0) reached" in capped["escalation_reason"]
    assert capped["trace"][-1] == "fallback:escalated"

    # 4. Sticky entry routes straight to tech.
    sticky = graph.invoke(
        _base_state("Update on outage?", active_agent="tech"),
        config={"recursion_limit": 12},
    )
    assert sticky["trace"] == ["triage:sticky->tech", "tech:done"]

    print("=== Network of Agents Demo (Offline) ===")
    print("Chain trace:", " -> ".join(chain["trace"]))
    print("Accumulated notes:", chain["notes"])
    print("Final answer:", chain["final_answer"])
    print("\nPing-pong test trace:", " -> ".join(pp["trace"]))
    print("Hop-cap test trace:", " -> ".join(capped["trace"]))
    print("Sticky entry trace:", " -> ".join(sticky["trace"]))
    print("\nAll assertions passed.")


if __name__ == "__main__":
    main()
