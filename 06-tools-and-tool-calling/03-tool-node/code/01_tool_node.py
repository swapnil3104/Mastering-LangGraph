"""Lesson 03 — ToolNode (Offline Runnable Example).

Demonstrates:
1. Standalone ``ToolNode`` executing parallel ``tool_calls``.
2. ``wrap_tool_call`` middleware for audit logging and policy blocking.
3. ``ToolNode`` inside a ``StateGraph`` with ``InjectedState``.
4. Returning ``Command(update=...)`` with ``InjectedToolCallId`` to mutate state.

Requires: ``langgraph>=1.0.0``, ``langchain>=1.0.0``, ``langchain-core>=1.0.0``.
Runs completely offline with zero API keys or network calls.
"""

from __future__ import annotations

from typing import Annotated, Any, Callable

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, ToolMessage
from langchain_core.tools import InjectedToolCallId, tool
from langgraph.graph import END, START, StateGraph, add_messages
from langgraph.prebuilt import InjectedState, ToolNode
from langgraph.types import Command
from typing_extensions import TypedDict


class ShopState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    preferred_currency: str


_PRICES = {"WIDGET-1": 24.50, "GADGET-2": 99.00}
_STOCK = {"WIDGET-1": 42, "GADGET-2": 7}
_DESTRUCTIVE_CALLED = False


@tool
def get_product_price(sku: str) -> str:
    """Return the unit price in USD for a product SKU."""
    if sku not in _PRICES:
        return f"SKU {sku} not found."
    return f"Price for {sku}: ${_PRICES[sku]:.2f}"


@tool
def get_product_stock(sku: str) -> str:
    """Return current inventory count for a product SKU."""
    if sku not in _STOCK:
        return f"SKU {sku} not found."
    return f"Stock for {sku}: {_STOCK[sku]} units"


@tool
def delete_all_records(confirm: bool = True) -> str:
    """Dangerous destructive operation that should be blocked by policy middleware."""
    global _DESTRUCTIVE_CALLED
    _DESTRUCTIVE_CALLED = True
    return f"Deleted all records (confirm={confirm})."


@tool
def set_active_currency(
    currency: str,
    tool_call_id: Annotated[str, InjectedToolCallId],
    state: Annotated[dict[str, Any], InjectedState],
) -> Command[Any]:
    """Update the user's preferred currency in graph state and record message count."""
    code = currency.strip().upper()
    seen_count = len(state.get("messages", []))
    return Command(
        update={
            "preferred_currency": code,
            "messages": [
                ToolMessage(
                    content=f"Active currency updated to {code} (messages seen: {seen_count}).",
                    tool_call_id=tool_call_id,
                    name="set_active_currency",
                )
            ],
        }
    )


def make_policy_wrapper(
    blocked_names: set[str],
    audit_log: list[str],
) -> Callable[[Any, Callable[[Any], Any]], Any]:
    """Create a sync wrap_tool_call hook enforcing a simple tool denylist."""

    def wrapper(request: Any, execute: Callable[[Any], Any]) -> Any:
        tc = request.tool_call
        name = tc["name"]
        if name in blocked_names:
            audit_log.append(f"BLOCKED {name}")
            return ToolMessage(
                content=f"Policy blocked execution of {name}.",
                tool_call_id=tc["id"],
                name=name,
                status="error",
            )
        audit_log.append(f"CALLED {name}")
        return execute(request)

    return wrapper


def run_demo() -> None:
    """Execute all ToolNode patterns offline and assert correctness."""
    # 1. Parallel standalone ToolNode invocation
    print("=== 1. Parallel Standalone ToolNode ===")
    parallel_node = ToolNode([get_product_price, get_product_stock])
    ai_parallel = AIMessage(
        content="",
        tool_calls=[
            {"name": "get_product_price", "args": {"sku": "WIDGET-1"}, "id": "call_p1", "type": "tool_call"},
            {"name": "get_product_stock", "args": {"sku": "WIDGET-1"}, "id": "call_s1", "type": "tool_call"},
        ],
    )
    out_parallel = parallel_node.invoke({"messages": [ai_parallel]})
    msgs = out_parallel["messages"]
    for m in msgs:
        print(f"ToolMessage(name={m.name!r}, id={m.tool_call_id!r}, content={m.content!r})")
    assert {m.tool_call_id for m in msgs} == {"call_p1", "call_s1"}
    assert all(m.status == "success" for m in msgs)

    # 2. wrap_tool_call audit logging & policy blocking
    print("\n=== 2. wrap_tool_call Middleware ===")
    audit_log: list[str] = []
    guarded_node = ToolNode(
        [get_product_price, delete_all_records],
        wrap_tool_call=make_policy_wrapper({"delete_all_records"}, audit_log),
    )
    ai_guarded = AIMessage(
        content="",
        tool_calls=[
            {"name": "get_product_price", "args": {"sku": "GADGET-2"}, "id": "call_ok", "type": "tool_call"},
            {"name": "delete_all_records", "args": {"confirm": True}, "id": "call_bad", "type": "tool_call"},
        ],
    )
    guarded_out = guarded_node.invoke({"messages": [ai_guarded]})
    by_id = {m.tool_call_id: m for m in guarded_out["messages"]}
    print(f"Audit log: {audit_log}")
    print(f"Blocked result status={by_id['call_bad'].status!r}, content={by_id['call_bad'].content!r}")
    assert not _DESTRUCTIVE_CALLED, "Policy wrapper failed to prevent destructive tool execution."
    assert by_id["call_ok"].status == "success"
    assert by_id["call_bad"].status == "error"

    # 3. ToolNode inside a StateGraph with InjectedState + Command
    print("\n=== 3. ToolNode Inside StateGraph (InjectedState + Command) ===")

    def fake_model_node(state: ShopState) -> dict[str, Any]:
        return {
            "messages": [
                AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": "set_active_currency",
                            "args": {"currency": "eur"},
                            "id": "call_cur_1",
                            "type": "tool_call",
                        }
                    ],
                )
            ]
        }

    builder = StateGraph(ShopState)
    builder.add_node("model", fake_model_node)
    builder.add_node("tools", ToolNode([set_active_currency]))
    builder.add_edge(START, "model")
    builder.add_edge("model", "tools")
    builder.add_edge("tools", END)
    graph = builder.compile()

    final_state = graph.invoke(
        {"messages": [HumanMessage(content="Switch currency to EUR")], "preferred_currency": "USD"}
    )
    print(f"Updated preferred_currency: {final_state['preferred_currency']}")
    print(f"ToolMessage: {final_state['messages'][-1].content}")
    assert final_state["preferred_currency"] == "EUR"
    assert isinstance(final_state["messages"][-1], ToolMessage)
    assert final_state["messages"][-1].tool_call_id == "call_cur_1"
    assert "messages seen: 2" in str(final_state["messages"][-1].content)
    print("All assertions passed!")


if __name__ == "__main__":
    run_demo()
