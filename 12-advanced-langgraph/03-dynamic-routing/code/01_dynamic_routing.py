"""Offline demonstration of dynamic routing in LangGraph (>=1.0.0).

Covers:
1. Atomic state update + navigation via Command(update=..., goto=...).
2. Variable-length map-reduce fan-out/fan-in using Send(node, payload).
3. Subgraph-to-parent routing using Command(..., graph=Command.PARENT).

Requires langgraph>=1.0.0. No API keys or network access required.
"""

from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, Send


class TicketState(TypedDict):
    """Parent state supporting Command triage and Send map-reduce aggregation."""

    text: str
    category: str
    items: list[str]
    processed: Annotated[list[str], operator.add]
    trail: Annotated[list[str], operator.add]


class WorkerPayload(TypedDict):
    """Compact per-task payload passed via Send."""

    item: str


def triage_node(state: TicketState) -> Command[Literal["billing", "parse_batch", "__end__"]]:
    """Classify the ticket and atomically update state + route to the next node."""
    lower = state["text"].lower()
    if "invoice" in lower:
        return Command(
            update={"category": "billing", "trail": ["triage->billing"]},
            goto="billing",
        )
    if "items:" in lower:
        return Command(
            update={"category": "batch", "trail": ["triage->parse_batch"]},
            goto="parse_batch",
        )
    return Command(
        update={"category": "closed", "trail": ["triage->end"]},
        goto=END,
    )


def billing_node(state: TicketState) -> dict[str, list[str]]:
    """Handle billing tickets."""
    del state
    return {"trail": ["billing_handled"]}


def parse_batch_node(state: TicketState) -> dict[str, object]:
    """Extract dynamic items from the ticket text."""
    raw = state["text"].split("items:", 1)[1]
    items = [part.strip() for part in raw.split(",") if part.strip()]
    return {"items": items, "trail": [f"parsed:{len(items)}"]}


def fan_out_items(state: TicketState) -> list[Send] | str:
    """Emit one Send task per item; guard the empty-list case explicitly."""
    if not state["items"]:
        return "aggregate"
    return [Send("process_item", {"item": item}) for item in state["items"]]


def process_item(payload: WorkerPayload) -> dict[str, list[str]]:
    """Worker invoked dynamically via Send; receives only WorkerPayload."""
    return {"processed": [f"ITEM:{payload['item']}"]}


def aggregate_node(state: TicketState) -> dict[str, list[str]]:
    """Reduce barrier node executing after all Send workers complete."""
    return {"trail": [f"aggregated:{len(state['processed'])}"]}


def build_routing_graph():
    """Compile the triage + dynamic map-reduce graph."""
    builder = StateGraph(TicketState)
    builder.add_node("triage", triage_node)
    builder.add_node("billing", billing_node)
    builder.add_node("parse_batch", parse_batch_node)
    builder.add_node("process_item", process_item)
    builder.add_node("aggregate", aggregate_node)

    builder.add_edge(START, "triage")
    # Note: NO static outgoing edge from 'triage' because triage returns Command.
    builder.add_edge("billing", END)
    builder.add_conditional_edges("parse_batch", fan_out_items, ["process_item", "aggregate"])
    builder.add_edge("process_item", "aggregate")
    builder.add_edge("aggregate", END)
    return builder.compile()


class ParentEscalationState(TypedDict):
    """Shared state keys between parent and escalation subgraph."""

    severity: str
    escalated: bool
    trail: Annotated[list[str], operator.add]


def sub_check_severity(state: ParentEscalationState) -> Command[Literal["__end__"]]:
    """Subgraph node that jumps directly to parent's 'parent_audit' when critical."""
    if state["severity"] == "critical":
        return Command(
            update={"escalated": True, "trail": ["sub_escalate"]},
            goto="parent_audit",
            graph=Command.PARENT,
        )
    return Command(update={"escalated": False, "trail": ["sub_resolved"]}, goto=END)


def build_escalation_parent_graph():
    """Compile a parent graph containing a subgraph using Command.PARENT."""
    sub_builder = StateGraph(ParentEscalationState)
    sub_builder.add_node("sub_check", sub_check_severity)
    sub_builder.add_edge(START, "sub_check")
    subgraph = sub_builder.compile()

    def parent_entry(state: ParentEscalationState) -> dict[str, list[str]]:
        del state
        return {"trail": ["parent_entry"]}

    def parent_audit(state: ParentEscalationState) -> dict[str, list[str]]:
        del state
        return {"trail": ["parent_audit"]}

    parent = StateGraph(ParentEscalationState)
    parent.add_node("parent_entry", parent_entry)
    parent.add_node("escalation_sub", subgraph)
    parent.add_node("parent_audit", parent_audit)

    parent.add_edge(START, "parent_entry")
    parent.add_edge("parent_entry", "escalation_sub")
    parent.add_edge("escalation_sub", END)
    parent.add_edge("parent_audit", END)
    return parent.compile()


def main() -> None:
    """Execute dynamic routing demonstrations and verify assertions."""
    print("=== 1. Command Triage Routing & Send Map-Reduce ===")
    graph = build_routing_graph()

    billing_res = graph.invoke(
        {"text": "Need copy of invoice #42", "category": "", "items": [], "processed": [], "trail": []}
    )
    print(f"Billing result: category={billing_res['category']} | trail={billing_res['trail']}")
    assert billing_res["category"] == "billing"
    assert billing_res["trail"] == ["triage->billing", "billing_handled"]

    batch_res = graph.invoke(
        {"text": "items: alpha, beta, gamma", "category": "", "items": [], "processed": [], "trail": []}
    )
    print(f"Batch result:   category={batch_res['category']} | processed={batch_res['processed']}")
    assert batch_res["category"] == "batch"
    assert sorted(batch_res["processed"]) == ["ITEM:alpha", "ITEM:beta", "ITEM:gamma"]
    assert batch_res["trail"][-1] == "aggregated:3"

    empty_batch = graph.invoke(
        {"text": "items:   ", "category": "", "items": [], "processed": [], "trail": []}
    )
    assert empty_batch["processed"] == []
    assert empty_batch["trail"][-1] == "aggregated:0"

    print("\n=== 2. Subgraph -> Parent Command.PARENT Routing ===")
    parent_graph = build_escalation_parent_graph()
    esc_res = parent_graph.invoke({"severity": "critical", "escalated": False, "trail": []})
    print(f"Escalation result: escalated={esc_res['escalated']} | trail={esc_res['trail']}")
    assert esc_res["escalated"] is True
    assert esc_res["trail"] == ["parent_entry", "sub_escalate", "parent_audit"]

    ok_res = parent_graph.invoke({"severity": "low", "escalated": False, "trail": []})
    assert ok_res["escalated"] is False
    assert ok_res["trail"] == ["parent_entry", "sub_resolved"]

    print("\nAll dynamic routing assertions passed.")


if __name__ == "__main__":
    main()
