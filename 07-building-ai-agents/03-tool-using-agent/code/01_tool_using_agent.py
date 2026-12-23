"""Lesson 03: Tool-Using Agent — Parallel Calls & Tool Error Recovery.

Demonstrates two essential production capabilities of `ToolNode`:
1. Parallel tool dispatch (two tool calls emitted in a single `AIMessage`).
2. Graceful error recovery via `ToolNode(handle_tool_errors=...)`, turning a
   `ValueError` into a `ToolMessage(status="error")` so the agent self-corrects.

Runs completely offline using a deterministic fake chat model.
"""

from __future__ import annotations

from typing import Any, Literal

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.tools import tool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Offline inventory & shipping data + validated tools
# ---------------------------------------------------------------------------
INVENTORY: dict[str, int] = {"SKU-PRO": 12, "SKU-STD": 40}
SHIPPING_ETA_DAYS: dict[str, int] = {"NY": 2, "CA": 4, "TX": 3}


class InventoryArgs(BaseModel):
    """Input schema for checking warehouse stock."""

    sku: str = Field(description="Exact uppercase SKU, e.g. 'SKU-PRO' or 'SKU-STD'.")


@tool(args_schema=InventoryArgs)
def check_inventory(sku: str) -> str:
    """Return available stock units for an exact catalog SKU."""
    if sku not in INVENTORY:
        raise ValueError(
            f"SKU '{sku}' not found. Use format 'SKU-PRO' or 'SKU-STD'."
        )
    return f"{INVENTORY[sku]} units of {sku} in stock"


@tool
def get_shipping_eta(region: Literal["NY", "CA", "TX"]) -> str:
    """Return estimated shipping duration in business days for a US region."""
    return f"ETA {SHIPPING_ETA_DAYS[region]} days to {region}"


def format_tool_error(exc: Exception) -> str:
    """Convert exceptions into concise, actionable feedback for the model."""
    return f"Tool error ({type(exc).__name__}): {exc}"


# ---------------------------------------------------------------------------
# Deterministic fake chat model covering parallel calls & error recovery
# ---------------------------------------------------------------------------
class OfflineToolChatModel(BaseChatModel):
    """Drives parallel dispatch and bad-SKU self-correction deterministically."""

    @property
    def _llm_type(self) -> str:
        return "offline-tool-chat-model"

    def bind_tools(self, tools: Any, **kwargs: Any) -> OfflineToolChatModel:
        return self

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        user_text = ""
        for msg in messages:
            if isinstance(msg, HumanMessage):
                user_text = str(msg.content).lower()
                break

        tool_msgs = [m for m in messages if isinstance(m, ToolMessage)]

        # Scenario 2: intentional bad SKU first -> recover after ToolMessage error.
        if "widget-pro" in user_text:
            if not tool_msgs:
                ai = AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": "check_inventory",
                            "args": {"sku": "widget-pro"},
                            "id": "call_bad_1",
                            "type": "tool_call",
                        }
                    ],
                )
                return ChatResult(generations=[ChatGeneration(message=ai)])

            if len(tool_msgs) == 1 and tool_msgs[0].status == "error":
                ai = AIMessage(
                    content="Retrying with normalized SKU format 'SKU-PRO'.",
                    tool_calls=[
                        {
                            "name": "check_inventory",
                            "args": {"sku": "SKU-PRO"},
                            "id": "call_retry_2",
                            "type": "tool_call",
                        }
                    ],
                )
                return ChatResult(generations=[ChatGeneration(message=ai)])

            final = AIMessage(content=f"Recovered after error: {tool_msgs[-1].content}.")
            return ChatResult(generations=[ChatGeneration(message=final)])

        # Scenario 1: parallel tool calling (inventory + shipping ETA at once).
        if not tool_msgs:
            ai = AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "check_inventory",
                        "args": {"sku": "SKU-PRO"},
                        "id": "call_inv_1",
                        "type": "tool_call",
                    },
                    {
                        "name": "get_shipping_eta",
                        "args": {"region": "NY"},
                        "id": "call_eta_2",
                        "type": "tool_call",
                    },
                ],
            )
            return ChatResult(generations=[ChatGeneration(message=ai)])

        combined = "; ".join(str(m.content) for m in tool_msgs)
        final = AIMessage(content=f"Ready to ship: {combined}.")
        return ChatResult(generations=[ChatGeneration(message=final)])


def build_tool_using_agent() -> Any:
    """Compile the tool-using agent with custom `handle_tool_errors`."""
    tools = [check_inventory, get_shipping_eta]
    model = OfflineToolChatModel().bind_tools(tools)

    def agent_node(state: MessagesState) -> dict[str, list[BaseMessage]]:
        return {"messages": [model.invoke(state["messages"])]}

    builder = StateGraph(MessagesState)
    builder.add_node("agent", agent_node)
    builder.add_node(
        "tools",
        ToolNode(tools, handle_tool_errors=format_tool_error),
    )
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", tools_condition)
    builder.add_edge("tools", "agent")
    return builder.compile()


def main() -> None:
    """Run parallel tool-call and error-recovery demos offline."""
    agent = build_tool_using_agent()

    print("=== 1. Parallel Tool Calling ===")
    res_parallel = agent.invoke(
        {"messages": [HumanMessage(content="Check SKU-PRO stock and shipping to NY.")]},
        config={"recursion_limit": 10},
    )
    p_tools = [m for m in res_parallel["messages"] if isinstance(m, ToolMessage)]
    print(f"ToolMessages returned: {len(p_tools)} -> {[m.name for m in p_tools]}")
    print("Final:", res_parallel["messages"][-1].content)
    assert len(p_tools) == 2
    assert {m.name for m in p_tools} == {"check_inventory", "get_shipping_eta"}
    assert "12 units of SKU-PRO" in str(res_parallel["messages"][-1].content)
    assert "ETA 2 days to NY" in str(res_parallel["messages"][-1].content)

    print("\n=== 2. Tool Error Recovery ===")
    res_recovery = agent.invoke(
        {"messages": [HumanMessage(content="Check stock for widget-pro.")]},
        config={"recursion_limit": 10},
    )
    r_tools = [m for m in res_recovery["messages"] if isinstance(m, ToolMessage)]
    print("Error observation:", r_tools[0].content)
    print(f"ToolMessages returned: {len(r_tools)} -> {[m.name for m in r_tools]}")
    print("Final:", res_recovery["messages"][-1].content)
    assert len(r_tools) == 2
    assert r_tools[0].status == "error"
    assert "not found" in str(r_tools[0].content)
    assert r_tools[1].status != "error"
    assert "12 units of SKU-PRO" in str(res_recovery["messages"][-1].content)

    print("\nAll assertions passed.")


if __name__ == "__main__":
    main()
