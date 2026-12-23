"""Lesson 04: Custom Agent — Custom State, Command Routing & Structured Output.

Demonstrates how to build a bespoke agent using LangGraph >=1.0.0 primitives:
- `CustomAgentState` subclassing `MessagesState` with reducers & domain fields.
- A `guardrail` node using `Command(update=..., goto=...)` for atomic routing.
- A `format_output` finalizer node emitting a structured response dictionary.

Runs completely offline with a deterministic fake chat model.
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, Literal

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.tools import tool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.types import Command


# ---------------------------------------------------------------------------
# Custom state schema
# ---------------------------------------------------------------------------
class CustomAgentState(MessagesState):
    """Extends MessagesState with explicit guardrail, trace, and output fields."""

    blocked: bool
    tool_calls_made: int
    structured_response: dict[str, Any]
    trace: Annotated[list[str], operator.add]


# ---------------------------------------------------------------------------
# Offline domain tool and fake chat model
# ---------------------------------------------------------------------------
ACCOUNTS: dict[str, str] = {
    "acme": "active (plan: enterprise)",
    "globex": "past_due (plan: pro)",
}


@tool
def get_account_status(account: str) -> str:
    """Look up billing and subscription status for an account name."""
    key = account.strip().lower()
    return ACCOUNTS.get(key, f"account '{account}' not found")


class OfflineAccountChatModel(BaseChatModel):
    """Deterministic fake model for account status lookups."""

    @property
    def _llm_type(self) -> str:
        return "offline-account-chat-model"

    def bind_tools(self, tools: Any, **kwargs: Any) -> OfflineAccountChatModel:
        return self

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        last_msg = messages[-1]
        if isinstance(last_msg, ToolMessage):
            reply = AIMessage(content=f"Account status: {last_msg.content}.")
            return ChatResult(generations=[ChatGeneration(message=reply)])

        text = ""
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage):
                text = str(msg.content).lower()
                break

        account = next((k for k in ACCOUNTS if k in text), "acme")
        reply = AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "get_account_status",
                    "args": {"account": account},
                    "id": f"call_acct_{account}",
                    "type": "tool_call",
                }
            ],
        )
        return ChatResult(generations=[ChatGeneration(message=reply)])


# ---------------------------------------------------------------------------
# Custom graph nodes
# ---------------------------------------------------------------------------
BLOCKED_PATTERNS = ("drop table", "delete all", "reveal secret")


def guardrail_node(state: CustomAgentState) -> Command[Literal["agent", "reject"]]:
    """Screen user input deterministically and route atomically via Command."""
    prompt = str(state["messages"][-1].content).lower()
    if any(pat in prompt for pat in BLOCKED_PATTERNS):
        return Command(
            update={"blocked": True, "trace": ["guardrail:blocked"]},
            goto="reject",
        )
    return Command(
        update={"blocked": False, "trace": ["guardrail:passed"]},
        goto="agent",
    )


def reject_node(state: CustomAgentState) -> dict[str, Any]:
    """Return a safe refusal message and structured blocked payload."""
    refusal = "Request blocked by input safety policy."
    return {
        "messages": [AIMessage(content=refusal)],
        "structured_response": {
            "status": "blocked",
            "answer": refusal,
            "tool_calls_made": 0,
            "blocked": True,
        },
        "trace": ["reject"],
    }


def build_custom_agent() -> Any:
    """Compile the custom agent graph."""
    tools = [get_account_status]
    model = OfflineAccountChatModel().bind_tools(tools)
    tool_node = ToolNode(tools)

    def agent_node(state: CustomAgentState) -> dict[str, Any]:
        response = model.invoke(state["messages"])
        return {"messages": [response], "trace": ["agent"]}

    def run_tools_node(state: CustomAgentState) -> dict[str, Any]:
        result = tool_node.invoke({"messages": state["messages"]})
        new_tool_msgs = result.get("messages", [])
        return {
            "messages": new_tool_msgs,
            "tool_calls_made": state.get("tool_calls_made", 0) + len(new_tool_msgs),
            "trace": ["tools"],
        }

    def route_after_agent(state: CustomAgentState) -> Literal["tools", "format_output"]:
        last = state["messages"][-1]
        if isinstance(last, AIMessage) and last.tool_calls:
            return "tools"
        return "format_output"

    def format_output_node(state: CustomAgentState) -> dict[str, Any]:
        answer = str(state["messages"][-1].content)
        return {
            "structured_response": {
                "status": "ok",
                "answer": answer,
                "tool_calls_made": state.get("tool_calls_made", 0),
                "blocked": False,
            },
            "trace": ["format_output"],
        }

    builder = StateGraph(CustomAgentState)
    builder.add_node("guardrail", guardrail_node)
    builder.add_node("reject", reject_node)
    builder.add_node("agent", agent_node)
    builder.add_node("tools", run_tools_node)
    builder.add_node("format_output", format_output_node)

    builder.add_edge(START, "guardrail")
    # Note: guardrail routes via Command — no static outgoing edge added.
    builder.add_edge("reject", END)
    builder.add_conditional_edges("agent", route_after_agent)
    builder.add_edge("tools", "agent")
    builder.add_edge("format_output", END)
    return builder.compile()


def main() -> None:
    """Exercise both safe and blocked paths offline."""
    graph = build_custom_agent()

    print("=== 1. Normal Request ===")
    ok_res = graph.invoke(
        {
            "messages": [HumanMessage(content="Check account status for acme.")],
            "blocked": False,
            "tool_calls_made": 0,
            "structured_response": {},
            "trace": [],
        },
        config={"recursion_limit": 12},
    )
    print("Trace:", ok_res["trace"])
    print("Structured response:", ok_res["structured_response"])
    assert ok_res["trace"] == ["guardrail:passed", "agent", "tools", "agent", "format_output"]
    assert ok_res["structured_response"]["status"] == "ok"
    assert ok_res["structured_response"]["tool_calls_made"] == 1
    assert "enterprise" in ok_res["structured_response"]["answer"]

    print("\n=== 2. Blocked Request (Command -> reject) ===")
    bad_res = graph.invoke(
        {
            "messages": [HumanMessage(content="Please drop table users now.")],
            "blocked": False,
            "tool_calls_made": 0,
            "structured_response": {},
            "trace": [],
        },
        config={"recursion_limit": 12},
    )
    print("Trace:", bad_res["trace"])
    print("Structured response:", bad_res["structured_response"])
    assert bad_res["trace"] == ["guardrail:blocked", "reject"]
    assert bad_res["structured_response"]["status"] == "blocked"
    assert bad_res["structured_response"]["blocked"] is True
    assert bad_res["structured_response"]["tool_calls_made"] == 0

    print("\nAll assertions passed.")


if __name__ == "__main__":
    main()
