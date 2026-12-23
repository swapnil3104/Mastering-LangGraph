"""Command API in LangGraph (v1.0+, offline, zero API keys).

Demonstrates:
1. Atomic state update + navigation via ``Command(update=..., goto=...)``.
2. ``Command[Literal[...]]`` return type hints for static edge discovery.
3. Mid-flight specialist handoff (``billing_agent`` -> ``tech_subgraph``).
4. Cross-boundary subgraph-to-parent jump via ``graph=Command.PARENT``.
5. Bounding decentralized handoffs with a ``hops`` / ``max_hops`` counter.
"""

from __future__ import annotations

from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command


class CaseState(TypedDict):
    """Shared state across parent graph and child tech subgraph."""

    message: str
    severity: str
    status: str
    last_handler: str
    resolution: str
    hops: int
    max_hops: int


# ---------------------------------------------------------------------------
# Child Subgraph: Tech Diagnostics (may resolve locally OR jump to PARENT)
# ---------------------------------------------------------------------------
def diagnose_issue(state: CaseState) -> Command[Literal["escalation_node", "__end__"]]:
    """Resolve normal technical issues or escalate straight to the parent graph."""
    hops = state["hops"] + 1
    msg = state["message"].lower()

    if "outage" in msg or "data loss" in msg or hops >= state["max_hops"]:
        # Jump directly out of the child subgraph into the parent's escalation_node.
        return Command(
            update={
                "status": "ESCALATED",
                "last_handler": "tech_subgraph->PARENT",
                "resolution": "Escalated from child subgraph due to outage/data loss or hop limit.",
                "hops": hops,
            },
            goto="escalation_node",
            graph=Command.PARENT,
        )

    # Normal finish inside the subgraph (returns to parent's outgoing edge or END).
    return Command(
        update={
            "status": "RESOLVED",
            "last_handler": "tech_subgraph",
            "resolution": "Technical fix applied automatically.",
            "hops": hops,
        },
        goto=END,
    )


def build_tech_subgraph():
    sub = StateGraph(CaseState)
    sub.add_node("diagnose_issue", diagnose_issue)
    sub.add_edge(START, "diagnose_issue")
    # No outgoing static edge from diagnose_issue: Command controls its exit.
    return sub.compile()


# ---------------------------------------------------------------------------
# Parent Graph: Command-Driven Triage & Specialist Handoffs
# ---------------------------------------------------------------------------
def triage_node(
    state: CaseState,
) -> Command[Literal["billing_agent", "tech_subgraph", "escalation_node"]]:
    """Entry node combining classification update and routing into one Command."""
    hops = state["hops"] + 1
    msg = state["message"].lower()

    if state["severity"] == "critical":
        return Command(
            update={"status": "ESCALATED", "last_handler": "triage_node", "hops": hops},
            goto="escalation_node",
        )

    if any(kw in msg for kw in ("invoice", "refund", "charge", "billing")):
        return Command(
            update={"status": "IN_BILLING", "last_handler": "triage_node", "hops": hops},
            goto="billing_agent",
        )

    return Command(
        update={"status": "IN_TECH", "last_handler": "triage_node", "hops": hops},
        goto="tech_subgraph",
    )


def billing_agent(
    state: CaseState,
) -> Command[Literal["tech_subgraph", "escalation_node", "__end__"]]:
    """Handle billing issues directly, or hand off to tech if webhook/API bug detected."""
    hops = state["hops"] + 1
    msg = state["message"].lower()

    if hops >= state["max_hops"]:
        return Command(
            update={"status": "ESCALATED", "last_handler": "billing_agent", "hops": hops},
            goto="escalation_node",
        )

    if "webhook" in msg or "api" in msg:
        # Seamless handoff directly to another node without returning to triage.
        return Command(
            update={"status": "HANDED_OFF_TO_TECH", "last_handler": "billing_agent", "hops": hops},
            goto="tech_subgraph",
        )

    return Command(
        update={
            "status": "RESOLVED",
            "last_handler": "billing_agent",
            "resolution": "Billing adjustment processed.",
            "hops": hops,
        },
        goto=END,
    )


def escalation_node(state: CaseState) -> dict[str, object]:
    """Terminal escalation handler reachable from triage, billing, or child subgraph."""
    return {
        "status": "ESCALATED",
        "last_handler": "escalation_node",
        "resolution": state["resolution"] or "Assigned to on-call lead.",
        "hops": state["hops"] + 1,
    }


def build_command_graph():
    """Compile the Command-driven multi-handler graph."""
    tech_subgraph = build_tech_subgraph()

    builder = StateGraph(CaseState)
    builder.add_node("triage_node", triage_node)
    builder.add_node("billing_agent", billing_agent)
    builder.add_node("tech_subgraph", tech_subgraph)
    builder.add_node("escalation_node", escalation_node)

    builder.add_edge(START, "triage_node")
    # Notice: NO outgoing add_edge calls from triage_node, billing_agent, or
    # tech_subgraph — Command controls transitions so nothing fires doubly.
    builder.add_edge("escalation_node", END)
    return builder.compile()


def _make_case(message: str, severity: str = "normal", max_hops: int = 5) -> CaseState:
    return {
        "message": message,
        "severity": severity,
        "status": "NEW",
        "last_handler": "",
        "resolution": "",
        "hops": 0,
        "max_hops": max_hops,
    }


if __name__ == "__main__":
    graph = build_command_graph()

    cases = [
        ("billing_ok", _make_case("Please refund my duplicate invoice"), "RESOLVED", "billing_agent", 2),
        ("billing_to_tec", _make_case("Billing invoice failed due to API webhook"), "RESOLVED", "tech_subgraph", 3),
        ("child_escalate", _make_case("Production outage causing data loss"), "ESCALATED", "escalation_node", 3),
        ("critical_jump", _make_case("Urgent security alert", severity="critical"), "ESCALATED", "escalation_node", 2),
    ]

    print("=== Command API Routing & Subgraph Handoffs ===")
    for label, payload, exp_status, exp_handler, exp_hops in cases:
        result = graph.invoke(payload, config={"recursion_limit": 15})
        print(
            f"  [{label:14s}] status={result['status']:10s} "
            f"hops={result['hops']} | handler={result['last_handler']}"
        )
        assert result["status"] == exp_status
        assert result["last_handler"] == exp_handler
        assert result["hops"] == exp_hops

    print("\nAll assertions passed.")
