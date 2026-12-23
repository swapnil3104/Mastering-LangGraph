"""Offline unit testing examples for LangGraph nodes, routers, and reducers.

Demonstrates how to test pure graph components in isolation using standard
assertions and ``langgraph>=1.0.0`` conventions with zero network calls or API keys.

Run:
    python 14-testing-and-observability/01-unit-testing/code/01_unit_testing.py
"""

from __future__ import annotations

import operator
from typing import Annotated, Literal
from typing_extensions import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command


class TicketState(TypedDict, total=False):
    """State schema for a customer support triage workflow."""

    raw_text: str
    normalized_text: str
    priority: Literal["low", "medium", "high"]
    category: Literal["billing", "technical", "general"]
    audit_log: Annotated[list[str], operator.add]
    escalated: bool


def merge_tags(existing: list[str] | None, update: list[str] | None) -> list[str]:
    """Custom reducer that merges tag lists while preserving insertion order."""
    seen: set[str] = set()
    merged: list[str] = []
    for item in (existing or []) + (update or []):
        cleaned = item.strip().lower()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            merged.append(cleaned)
    return merged


def normalize_ticket(state: TicketState) -> dict[str, object]:
    """Normalize raw ticket text and record an audit entry."""
    raw = state.get("raw_text", "")
    normalized = " ".join(raw.strip().lower().split())
    if not normalized:
        raise ValueError("raw_text must contain non-whitespace characters")
    return {
        "normalized_text": normalized,
        "audit_log": ["normalized"],
    }


def classify_ticket(state: TicketState) -> dict[str, object]:
    """Rule-based classifier node that determines category and priority."""
    text = state.get("normalized_text", "")
    if any(word in text for word in ("invoice", "refund", "charge", "billing")):
        category: Literal["billing", "technical", "general"] = "billing"
    elif any(word in text for word in ("error", "crash", "timeout", "500", "bug")):
        category = "technical"
    else:
        category = "general"

    if any(word in text for word in ("outage", "urgent", "double charge", "500")):
        priority: Literal["low", "medium", "high"] = "high"
    elif category in ("billing", "technical"):
        priority = "medium"
    else:
        priority = "low"

    return {
        "category": category,
        "priority": priority,
        "audit_log": [f"classified:{category}:{priority}"],
    }


def route_ticket(state: TicketState) -> Literal["escalate", "standard_queue"]:
    """Conditional edge router sending high-priority tickets to escalation."""
    if state.get("priority") == "high":
        return "escalate"
    return "standard_queue"


def escalate_with_command(
    state: TicketState,
) -> Command[Literal["__end__"]]:
    """Node returning a Command to combine state update with explicit routing."""
    return Command(
        update={
            "escalated": True,
            "audit_log": [f"escalated:{state.get('category', 'general')}"],
        },
        goto=END,
    )


def standard_queue(state: TicketState) -> dict[str, object]:
    """Standard queue handler for non-urgent tickets."""
    return {
        "escalated": False,
        "audit_log": [f"queued:{state.get('category', 'general')}"],
    }


def build_triage_graph():
    """Construct and compile the triage graph without checkpointer for unit tests."""
    builder = StateGraph(TicketState)
    builder.add_node("normalize", normalize_ticket)
    builder.add_node("classify", classify_ticket)
    builder.add_node("escalate", escalate_with_command)
    builder.add_node("standard_queue", standard_queue)

    builder.add_edge(START, "normalize")
    builder.add_edge("normalize", "classify")
    builder.add_conditional_edges(
        "classify",
        route_ticket,
        {"escalate": "escalate", "standard_queue": "standard_queue"},
    )
    builder.add_edge("standard_queue", END)
    return builder.compile()


def test_normalize_ticket_node() -> None:
    """Verify whitespace cleanup and audit log emission."""
    result = normalize_ticket({"raw_text": "  Urgent   ERROR 500!  "})
    assert result["normalized_text"] == "urgent error 500!"
    assert result["audit_log"] == ["normalized"]

    try:
        normalize_ticket({"raw_text": "   "})
    except ValueError as exc:
        assert "non-whitespace" in str(exc)
    else:
        raise AssertionError("Expected ValueError for blank raw_text")


def test_classify_ticket_and_router() -> None:
    """Verify classification rules and conditional routing outputs."""
    urgent_billing = classify_ticket(
        {"normalized_text": "double charge on my monthly invoice"}
    )
    assert urgent_billing["category"] == "billing"
    assert urgent_billing["priority"] == "high"
    assert route_ticket(urgent_billing) == "escalate"

    general_inquiry = classify_ticket(
        {"normalized_text": "how do i update my display name"}
    )
    assert general_inquiry["category"] == "general"
    assert general_inquiry["priority"] == "low"
    assert route_ticket(general_inquiry) == "standard_queue"


def test_custom_reducer_idempotence_and_order() -> None:
    """Verify custom reducer deduplicates case-insensitively and preserves order."""
    merged = merge_tags(["Billing", " Urgent "], ["urgent", "VIP", ""])
    assert merged == ["billing", "urgent", "vip"]
    assert merge_tags(None, ["Alpha"]) == ["alpha"]
    assert merge_tags(["alpha"], None) == ["alpha"]


def test_command_node_contract() -> None:
    """Verify Command return value carries both state patch and goto target."""
    cmd = escalate_with_command({"category": "technical"})
    assert isinstance(cmd, Command)
    assert cmd.goto == END
    assert cmd.update["escalated"] is True
    assert cmd.update["audit_log"] == ["escalated:technical"]


def test_compiled_graph_node_execution_parity() -> None:
    """Smoke-test compiled graph routes high and low priority tickets properly."""
    graph = build_triage_graph()
    high = graph.invoke({"raw_text": "Production outage: API returning 500"})
    assert high["escalated"] is True
    assert high["category"] == "technical"
    assert high["priority"] == "high"
    assert high["audit_log"] == [
        "normalized",
        "classified:technical:high",
        "escalated:technical",
    ]

    low = graph.invoke({"raw_text": "Where can I find documentation?"})
    assert low["escalated"] is False
    assert low["category"] == "general"
    assert low["audit_log"] == [
        "normalized",
        "classified:general:low",
        "queued:general",
    ]


def main() -> None:
    """Run all offline unit test checks."""
    tests = [
        test_normalize_ticket_node,
        test_classify_ticket_and_router,
        test_custom_reducer_idempotence_and_order,
        test_command_node_contract,
        test_compiled_graph_node_execution_parity,
    ]
    for fn in tests:
        fn()
        print(f"PASS: {fn.__name__}")
    print(f"All {len(tests)} unit tests passed.")


if __name__ == "__main__":
    main()
