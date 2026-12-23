"""Multi-Way Routing in LangGraph (v1.0+, offline, zero API keys).

Demonstrates the canonical Classifier -> Confidence Gate -> Specialist -> Formatter
routing pattern:
1. A classifier node scores all candidate intents and detects ties.
2. A pure dispatch router enforces a minimum confidence threshold and safe fallback.
3. Independent specialist nodes return a consistent response envelope.
4. Swapping rule-based classification for an LLM requires zero topology changes.
"""

from __future__ import annotations

import operator
import re
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph

RouteName = Literal["billing", "technical", "sales", "fallback"]
MIN_CONFIDENCE = 0.6

ROUTE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "billing": ("invoice", "refund", "charge", "payment", "subscription", "duplicate"),
    "technical": ("error", "crash", "bug", "timeout", "500", "api", "latency"),
    "sales": ("pricing", "quote", "enterprise", "demo", "discount", "trial"),
}


class TicketState(TypedDict):
    """Shared state for the support ticket routing workflow."""

    message: str
    route: RouteName
    confidence: float
    route_reason: str
    queue: str
    priority: str
    response: str
    trace: Annotated[list[str], operator.add]


def classify_ticket(state: TicketState) -> dict[str, object]:
    """Score every category deterministically; drop confidence on ties or zero hits."""
    tokens = set(re.findall(r"[a-z0-9]+", state["message"].lower()))
    scores = {
        intent: sum(1 for kw in keywords if kw in tokens)
        for intent, keywords in ROUTE_KEYWORDS.items()
    }
    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    top_intent, top_score = ranked[0]
    runner_up_score = ranked[1][1]

    if top_score == 0:
        return {
            "route": "fallback",
            "confidence": 0.30,
            "route_reason": "No specialist keywords matched",
            "trace": ["classify_ticket"],
        }

    if top_score == runner_up_score:
        tied = [intent for intent, sc in ranked if sc == top_score]
        return {
            "route": "fallback",
            "confidence": 0.45,
            "route_reason": f"Ambiguous tie between {', '.join(sorted(tied))}",
            "trace": ["classify_ticket"],
        }

    # Margin over runner-up gives a simple, deterministic confidence proxy.
    confidence = min(1.0, 0.5 + 0.25 * (top_score - runner_up_score))
    return {
        "route": top_intent,
        "confidence": confidence,
        "route_reason": f"Matched {top_score} '{top_intent}' keyword(s)",
        "trace": ["classify_ticket"],
    }


def select_specialist(state: TicketState) -> RouteName:
    """Pure dispatch function: enforces confidence threshold and allowed routes."""
    if state["confidence"] < MIN_CONFIDENCE:
        return "fallback"
    if state["route"] in ("billing", "technical", "sales"):
        return state["route"]
    return "fallback"


def handle_billing(state: TicketState) -> dict[str, object]:
    """Specialist handler for payment, invoice, and refund requests."""
    return {
        "queue": "BILLING-OPS",
        "priority": "P2",
        "response": "Routed to Billing Ops for invoice/refund verification.",
        "trace": ["handle_billing"],
    }


def handle_technical(state: TicketState) -> dict[str, object]:
    """Specialist handler for bugs, outages, and API issues."""
    return {
        "queue": "ENG-SUPPORT",
        "priority": "P1",
        "response": "Routed to Engineering Support with log-collection checklist.",
        "trace": ["handle_technical"],
    }


def handle_sales(state: TicketState) -> dict[str, object]:
    """Specialist handler for quotes, demos, and enterprise plans."""
    return {
        "queue": "SALES-DESK",
        "priority": "P2",
        "response": "Routed to Sales Desk to schedule demo and prepare quote.",
        "trace": ["handle_sales"],
    }


def handle_fallback(state: TicketState) -> dict[str, object]:
    """Safe default handler for ambiguous, tied, or low-confidence tickets."""
    return {
        "queue": "GENERAL-TRIAGE",
        "priority": "P3",
        "response": f"Needs manual triage ({state['route_reason']}).",
        "trace": ["handle_fallback"],
    }


def format_response(state: TicketState) -> dict[str, object]:
    """Normalize final ticket metadata before ending."""
    summary = f"[{state['queue']}|{state['priority']}] {state['response']}"
    return {"response": summary, "trace": ["format_response"]}


def build_router_graph():
    """Compile the multi-way support ticket routing graph."""
    builder = StateGraph(TicketState)
    builder.add_node("classify_ticket", classify_ticket)
    builder.add_node("handle_billing", handle_billing)
    builder.add_node("handle_technical", handle_technical)
    builder.add_node("handle_sales", handle_sales)
    builder.add_node("handle_fallback", handle_fallback)
    builder.add_node("format_response", format_response)

    builder.add_edge(START, "classify_ticket")
    builder.add_conditional_edges(
        "classify_ticket",
        select_specialist,
        {
            "billing": "handle_billing",
            "technical": "handle_technical",
            "sales": "handle_sales",
            "fallback": "handle_fallback",
        },
    )
    for specialist in ("handle_billing", "handle_technical", "handle_sales", "handle_fallback"):
        builder.add_edge(specialist, "format_response")
    builder.add_edge("format_response", END)
    return builder.compile()


def _make_ticket(message: str) -> TicketState:
    return {
        "message": message,
        "route": "fallback",
        "confidence": 0.0,
        "route_reason": "",
        "queue": "",
        "priority": "",
        "response": "",
        "trace": [],
    }


if __name__ == "__main__":
    graph = build_router_graph()

    test_cases = [
        ("I need a refund for a duplicate invoice charge", "billing", "BILLING-OPS"),
        ("Our API request fails with a 500 timeout error", "technical", "ENG-SUPPORT"),
        ("Can we get an enterprise pricing quote and demo?", "sales", "SALES-DESK"),
        ("Hello, I have a quick question about my account", "fallback", "GENERAL-TRIAGE"),
        ("Invoice timeout on my account", "fallback", "GENERAL-TRIAGE"),
    ]

    print("=== Support Ticket Routing Results ===")
    for msg, expected_route, expected_queue in test_cases:
        result = graph.invoke(_make_ticket(msg))
        print(
            f"  route={result['route']:9s} conf={result['confidence']:.2f} "
            f"queue={result['queue']:14s} | '{msg}'"
        )
        assert result["route"] == expected_route
        assert result["queue"] == expected_queue
        assert result["trace"][0] == "classify_ticket"
        assert result["trace"][-1] == "format_response"

    print("\nAll assertions passed.")
