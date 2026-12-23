"""Lesson 04 — Tool-Calling Workflow (Offline Runnable Example).

Demonstrates:
1. Full cyclic ``StateGraph`` loop: ``START -> model -> tools_condition -> tools -> model -> END``.
2. Multi-step tool chaining (``find_latest_order`` -> ``get_shipment_status`` -> final synthesis).
3. Loop safety via ``config={"recursion_limit": ...}`` catching ``GraphRecursionError``.

Requires: ``langgraph>=1.0.0``, ``langchain>=1.0.0``, ``langchain-core>=1.0.0``.
Runs completely offline with deterministic fake chat models (no API keys needed).
"""

from __future__ import annotations

from typing import Any, Callable, Sequence

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, AnyMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import Runnable
from langchain_core.tools import BaseTool, tool
from langgraph.errors import GraphRecursionError
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from pydantic import BaseModel, Field


@tool
def find_latest_order(customer_name: str) -> str:
    """Return the most recent order ID for a given customer name."""
    orders = {"alice": "ORD-402", "bob": "ORD-519"}
    return orders.get(customer_name.strip().lower(), "NO-ORDER-FOUND")


@tool
def get_shipment_status(order_id: str) -> str:
    """Look up current carrier shipment status for a known order ID."""
    statuses = {
        "ORD-402": "Order ORD-402 is delayed — arriving Friday.",
        "ORD-519": "Order ORD-519 was delivered yesterday.",
    }
    return statuses.get(order_id.strip().upper(), f"No tracking data for {order_id}.")


class MultiStepWorkflowChatModel(BaseChatModel):
    """Deterministic fake chat model demonstrating 2-step tool chaining."""

    bound_tool_names: list[str] = Field(default_factory=list)
    runaway_mode: bool = False

    @property
    def _llm_type(self) -> str:
        return "multi-step-workflow-fake-model"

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
        if self.runaway_mode:
            step = sum(1 for m in messages if isinstance(m, ToolMessage)) + 1
            return ChatResult(
                generations=[
                    ChatGeneration(
                        message=AIMessage(
                            content="",
                            tool_calls=[
                                {
                                    "name": "find_latest_order",
                                    "args": {"customer_name": "Alice"},
                                    "id": f"call_loop_{step}",
                                    "type": "tool_call",
                                }
                            ],
                        )
                    )
                ]
            )

        tool_messages = [m for m in messages if isinstance(m, ToolMessage)]

        # Step 1: no tool results yet -> find the customer's latest order ID.
        if len(tool_messages) == 0:
            return ChatResult(
                generations=[
                    ChatGeneration(
                        message=AIMessage(
                            content="",
                            tool_calls=[
                                {
                                    "name": "find_latest_order",
                                    "args": {"customer_name": "Alice"},
                                    "id": "call_step_1",
                                    "type": "tool_call",
                                }
                            ],
                        )
                    )
                ]
            )

        # Step 2: we have order ID -> fetch shipment status for that order ID.
        if len(tool_messages) == 1 and tool_messages[0].name == "find_latest_order":
            order_id = str(tool_messages[0].content)
            return ChatResult(
                generations=[
                    ChatGeneration(
                        message=AIMessage(
                            content="",
                            tool_calls=[
                                {
                                    "name": "get_shipment_status",
                                    "args": {"order_id": order_id},
                                    "id": "call_step_2",
                                    "type": "tool_call",
                                }
                            ],
                        )
                    )
                ]
            )

        # Step 3: synthesize final user-facing answer from chained ToolMessages.
        order_id = str(tool_messages[0].content)
        status_text = str(tool_messages[1].content)
        final_text = f"Alice's latest order is {order_id}. Status: {status_text}"
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=final_text))])


def build_workflow(model: BaseChatModel, tools: list[BaseTool]) -> Any:
    """Compile the canonical LangGraph tool-calling loop."""
    bound_model = model.bind_tools(tools)

    def model_node(state: MessagesState) -> dict[str, list[AnyMessage]]:
        return {"messages": [bound_model.invoke(state["messages"])]}

    graph = StateGraph(MessagesState)
    graph.add_node("model", model_node)
    graph.add_node("tools", ToolNode(tools))

    graph.add_edge(START, "model")
    graph.add_conditional_edges("model", tools_condition)
    graph.add_edge("tools", "model")
    return graph.compile()


def run_demo() -> None:
    """Run both a normal 2-hop workflow and a recursion_limit guard test."""
    tools: list[BaseTool] = [find_latest_order, get_shipment_status]
    app = build_workflow(MultiStepWorkflowChatModel(), tools)

    print("=== Workflow Execution Trace ===")
    result = app.invoke(
        {"messages": [HumanMessage(content="Where is Alice's latest order?")]},
        config={"recursion_limit": 10},
    )
    for idx, msg in enumerate(result["messages"]):
        if isinstance(msg, AIMessage) and msg.tool_calls:
            names = [tc["name"] for tc in msg.tool_calls]
            print(f"[{idx}] AIMessage: tool_calls={names}")
        elif isinstance(msg, ToolMessage):
            print(f"[{idx}] ToolMessage ({msg.name}): {msg.content}")
        else:
            print(f"[{idx}] {type(msg).__name__}: {msg.content}")

    tool_msgs = [m for m in result["messages"] if isinstance(m, ToolMessage)]
    print(f"\nTotal tool rounds: {len(tool_msgs)}")
    assert len(tool_msgs) == 2
    assert tool_msgs[0].content == "ORD-402"
    assert "arriving Friday" in str(tool_msgs[1].content)
    assert isinstance(result["messages"][-1], AIMessage)
    assert not result["messages"][-1].tool_calls

    # Loop guard test: runaway model stopped cleanly by recursion_limit
    print("\n=== Loop Guard Test (recursion_limit) ===")
    runaway_app = build_workflow(MultiStepWorkflowChatModel(runaway_mode=True), tools)
    hit_limit = False
    try:
        runaway_app.invoke(
            {"messages": [HumanMessage(content="Loop forever")]},
            config={"recursion_limit": 6},
        )
    except GraphRecursionError:
        hit_limit = True
    assert hit_limit, "Expected GraphRecursionError when exceeding recursion_limit."
    print("Caught expected GraphRecursionError on runaway model.")
    print("All assertions passed!")


if __name__ == "__main__":
    run_demo()
