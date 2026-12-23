"""Basic shared state flowing across sequential LangGraph nodes.

Demonstrates how a single TypedDict state schema acts as the shared contract
across nodes in a linear StateGraph pipeline:
    START -> calculate_total -> confirm_order -> END
"""

from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class OrderState(TypedDict):
    """Shared state schema representing an order moving through fulfillment."""

    item: str
    quantity: int
    unit_price: float
    total: float
    status: str


def calculate_total(state: OrderState) -> dict[str, Any]:
    """Compute the order total from quantity and unit_price.

    Returns only the derived `total` key so LangGraph leaves all other
    channels untouched via default partial-merge semantics.
    """
    return {"total": state["quantity"] * state["unit_price"]}


def confirm_order(state: OrderState) -> dict[str, Any]:
    """Build a human-readable confirmation string using updated state."""
    return {
        "status": f"Confirmed {state['quantity']}x {state['item']} for ${state['total']:.2f}"
    }


def build_graph() -> CompiledStateGraph[Any, Any, Any, Any]:
    """Construct and compile the sequential order-processing graph."""
    builder = StateGraph(OrderState)
    builder.add_node("calculate_total", calculate_total)
    builder.add_node("confirm_order", confirm_order)
    builder.add_edge(START, "calculate_total")
    builder.add_edge("calculate_total", "confirm_order")
    builder.add_edge("confirm_order", END)
    return builder.compile()


if __name__ == "__main__":
    app = build_graph()
    # Provide all required TypedDict keys in the initial state snapshot.
    result = app.invoke(
        {
            "item": "LangGraph Handbook",
            "quantity": 2,
            "unit_price": 19.5,
            "total": 0.0,
            "status": "new",
        }
    )
    print(result)
