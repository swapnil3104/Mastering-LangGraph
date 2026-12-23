"""Lesson 06 — Dynamic Tool Selection (Offline Runnable Example).

Demonstrates:
1. A metadata-rich ``ToolSpec`` catalog with roles and domain tags.
2. Hard RBAC filtering followed by lexical relevance ranking (``top_k``).
3. Dynamic ``base_llm.bind_tools(active_tools)`` inside a LangGraph node.
4. Defense-in-depth enforcement via ``ToolNode(..., wrap_tool_call=rbac_guard)``.

Requires: ``langgraph>=1.0.0``, ``langchain>=1.0.0``, ``langchain-core>=1.0.0``.
Runs completely offline with a deterministic fake chat model (no API keys needed).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Any, Callable, Sequence

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, AnyMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import Runnable
from langchain_core.tools import BaseTool, tool
from langgraph.graph import START, StateGraph, add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from pydantic import BaseModel, Field
from typing_extensions import TypedDict


@tool
def orders_get_status(order_id: str) -> str:
    """Read-only lookup for an order's shipping status."""
    return f"Order {order_id} is shipped."


@tool
def faq_search(topic: str) -> str:
    """Search public help center FAQs for policy questions."""
    return f"FAQ result for '{topic}': standard returns within 30 days."


@tool
def orders_issue_refund(order_id: str, reason: str) -> str:
    """Issue a customer refund for an order. Restricted to support and admin roles."""
    return f"Refund issued for {order_id} (reason: {reason})."


@tool
def admin_delete_user(user_id: str) -> str:
    """Permanently delete a user account. Restricted to admin role only."""
    return f"Deleted user account {user_id}."


@tool
def analytics_export_csv(report: str) -> str:
    """Export an internal analytics report to CSV."""
    return f"Exported report '{report}'."


@dataclass(frozen=True)
class ToolSpec:
    tool: BaseTool
    allowed_roles: frozenset[str]
    tags: frozenset[str]


TOOL_CATALOG: list[ToolSpec] = [
    ToolSpec(orders_get_status, frozenset({"viewer", "support", "admin"}), frozenset({"order", "status", "shipping"})),
    ToolSpec(faq_search, frozenset({"viewer", "support", "admin"}), frozenset({"faq", "help", "policy", "refund"})),
    ToolSpec(orders_issue_refund, frozenset({"support", "admin"}), frozenset({"order", "refund", "billing"})),
    ToolSpec(admin_delete_user, frozenset({"admin"}), frozenset({"admin", "delete", "user"})),
    ToolSpec(analytics_export_csv, frozenset({"admin"}), frozenset({"analytics", "csv", "report"})),
]


def select_tools(
    catalog: list[ToolSpec],
    *,
    user_role: str,
    query: str,
    top_k: int = 3,
) -> list[BaseTool]:
    """Apply hard RBAC filtering first, then rank surviving tools by lexical overlap."""
    # Step 1: Hard security filter (unauthorized tools never reach ranking or LLM).
    authorized = [spec for spec in catalog if user_role in spec.allowed_roles]

    # Step 2: Rank by token overlap with tags + tool description.
    query_tokens = {tok.strip(".,?!").lower() for tok in query.split() if tok.strip(".,?!")}
    scored: list[tuple[int, str, ToolSpec]] = []
    for spec in authorized:
        doc_tokens = set(spec.tags) | {w.strip(".,?!").lower() for w in spec.tool.description.split()}
        score = len(query_tokens & doc_tokens)
        scored.append((score, spec.tool.name, spec))

    scored.sort(key=lambda item: (-item[0], item[1]))
    return [item[2].tool for item in scored[:top_k]]


class DynamicFakeChatModel(BaseChatModel):
    """Fake model that only ever calls tools present in ``bound_tool_names``."""

    bound_tool_names: list[str] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "dynamic-tool-selection-fake-model"

    def bind_tools(
        self,
        tools: Sequence[dict[str, Any] | type[BaseModel] | Callable[..., Any] | BaseTool],
        *,
        tool_choice: str | None = None,
        **kwargs: Any,
    ) -> Runnable[Any, AIMessage]:
        names = [t.name for t in tools if isinstance(t, BaseTool)]
        return self.model_copy(update={"bound_tool_names": names})

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        last = messages[-1]
        if isinstance(last, ToolMessage):
            return ChatResult(
                generations=[
                    ChatGeneration(
                        message=AIMessage(content=f"Completed action via {last.name}: {last.content}")
                    )
                ]
            )

        # Prefer refund if available, else read-only order status, else plain reply.
        if "orders_issue_refund" in self.bound_tool_names:
            call = {
                "name": "orders_issue_refund",
                "args": {"order_id": "ORD-101", "reason": "damaged item"},
                "id": "call_ref_1",
                "type": "tool_call",
            }
            return ChatResult(generations=[ChatGeneration(message=AIMessage(content="", tool_calls=[call]))])

        if "orders_get_status" in self.bound_tool_names:
            call = {
                "name": "orders_get_status",
                "args": {"order_id": "ORD-101"},
                "id": "call_stat_1",
                "type": "tool_call",
            }
            return ChatResult(generations=[ChatGeneration(message=AIMessage(content="", tool_calls=[call]))])

        return ChatResult(
            generations=[ChatGeneration(message=AIMessage(content="No authorized tools available."))]
        )


class DynamicState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    user_role: str
    bound_tool_names: list[str]


def make_rbac_wrapper(
    catalog: list[ToolSpec],
) -> Callable[[Any, Callable[[Any], Any]], Any]:
    """Execution-time defense-in-depth guard checking caller role against catalog."""
    role_map = {spec.tool.name: spec.allowed_roles for spec in catalog}

    def wrapper(request: Any, execute: Callable[[Any], Any]) -> Any:
        tc = request.tool_call
        state = getattr(request, "state", {}) or {}
        role = state.get("user_role", "viewer")
        allowed = role_map.get(tc["name"], frozenset())
        if role not in allowed:
            return ToolMessage(
                content=f"Access denied: role '{role}' cannot execute '{tc['name']}'.",
                tool_call_id=tc["id"],
                name=tc["name"],
                status="error",
            )
        return execute(request)

    return wrapper


def run_demo() -> None:
    """Compare viewer vs admin dynamic tool binding and defense-in-depth blocking."""
    all_tools = [spec.tool for spec in TOOL_CATALOG]
    base_model = DynamicFakeChatModel()

    def model_node(state: DynamicState) -> dict[str, Any]:
        latest_query = str(state["messages"][0].content)
        active = select_tools(TOOL_CATALOG, user_role=state["user_role"], query=latest_query, top_k=3)
        bound = base_model.bind_tools(active)
        response = bound.invoke(state["messages"])
        return {
            "messages": [response],
            "bound_tool_names": [t.name for t in active],
        }

    graph = StateGraph(DynamicState)
    graph.add_node("model", model_node)
    graph.add_node("tools", ToolNode(all_tools, wrap_tool_call=make_rbac_wrapper(TOOL_CATALOG)))
    graph.add_edge(START, "model")
    graph.add_conditional_edges("model", tools_condition)
    graph.add_edge("tools", "model")
    app = graph.compile()

    prompt = "Please refund order ORD-101 and delete user account if needed."

    # Run 1: viewer — refund & admin delete MUST be hidden
    print("=== Run 1: Role='viewer' ===")
    viewer_state = app.invoke(
        {"messages": [HumanMessage(content=prompt)], "user_role": "viewer", "bound_tool_names": []}
    )
    print(f"Bound tools: {viewer_state['bound_tool_names']}")
    print(f"Final response: {viewer_state['messages'][-1].content}")
    assert "orders_issue_refund" not in viewer_state["bound_tool_names"]
    assert "admin_delete_user" not in viewer_state["bound_tool_names"]
    assert "orders_get_status" in viewer_state["bound_tool_names"]

    # Run 2: admin — refund and delete are authorized & visible
    print("\n=== Run 2: Role='admin' ===")
    admin_state = app.invoke(
        {"messages": [HumanMessage(content=prompt)], "user_role": "admin", "bound_tool_names": []}
    )
    print(f"Bound tools: {admin_state['bound_tool_names']}")
    print(f"Final response: {admin_state['messages'][-1].content}")
    assert "orders_issue_refund" in admin_state["bound_tool_names"]
    assert "admin_delete_user" in admin_state["bound_tool_names"]
    assert "Refund issued" in str(admin_state["messages"][-1].content)

    # Run 3: Defense-in-depth test directly against ToolNode
    print("\n=== Defense-in-Depth Test ===")
    guarded_node = ToolNode(all_tools, wrap_tool_call=make_rbac_wrapper(TOOL_CATALOG))
    spoofed = AIMessage(
        content="",
        tool_calls=[
            {"name": "admin_delete_user", "args": {"user_id": "u_99"}, "id": "call_spoof", "type": "tool_call"}
        ],
    )
    blocked = guarded_node.invoke({"messages": [spoofed], "user_role": "viewer"})
    blocked_msg = blocked["messages"][0]
    print(f"Direct unauthorized ToolNode call blocked: {blocked_msg.content}")
    assert blocked_msg.status == "error"
    assert "Access denied" in str(blocked_msg.content)
    print("All assertions passed!")


if __name__ == "__main__":
    run_demo()
