"""Lesson 02: ReAct Agent — Multi-Hop Thought -> Action -> Observation Loop.

Implements a transparent 2-hop ReAct agent using current LangGraph >=1.0.0
primitives (`StateGraph`, `MessagesState`, `ToolNode`, `tools_condition`).

NOTE: For prebuilt ReAct agents in LangGraph/LangChain >=1.0.0, use
`from langchain.agents import create_agent` (which replaces the deprecated
`langgraph.prebuilt.create_react_agent`). We use `StateGraph` here so every
Thought -> Action -> Observation transition is explicit and inspectable.

Runs completely offline with a deterministic fake chat model.
"""

from __future__ import annotations

import re
from typing import Any

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.tools import tool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition


# ---------------------------------------------------------------------------
# Offline pricing & discount catalog + tools
# ---------------------------------------------------------------------------
PLAN_PRICES: dict[str, float] = {
    "starter": 19.0,
    "pro": 49.0,
    "enterprise": 129.0,
}

CUSTOMER_DISCOUNTS: dict[str, float] = {
    "acme": 0.20,
    "globex": 0.10,
    "initech": 0.0,
}


@tool
def lookup_plan_price(plan: str) -> float:
    """Return the monthly USD unit price per seat for a subscription plan."""
    key = plan.strip().lower()
    if key not in PLAN_PRICES:
        raise ValueError(f"Unknown plan '{plan}'. Valid: {sorted(PLAN_PRICES)}")
    return PLAN_PRICES[key]


@tool
def lookup_customer_discount(customer: str) -> float:
    """Return the negotiated fractional discount (0.0 to 1.0) for a customer."""
    key = customer.strip().lower()
    return CUSTOMER_DISCOUNTS.get(key, 0.0)


# ---------------------------------------------------------------------------
# Deterministic multi-hop ReAct chat model
# ---------------------------------------------------------------------------
class OfflineReActChatModel(BaseChatModel):
    """Simulates a ReAct LLM that alternates Thoughts, Tool Calls, and Answers."""

    @property
    def _llm_type(self) -> str:
        return "offline-react-chat-model"

    def bind_tools(self, tools: Any, **kwargs: Any) -> OfflineReActChatModel:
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

        qty_match = re.search(r"\b(\d+)\b", user_text)
        quantity = int(qty_match.group(1)) if qty_match else 1
        plan = next((p for p in PLAN_PRICES if p in user_text), "pro")
        customer = next((c for c in CUSTOMER_DISCOUNTS if c in user_text), "unknown")

        # Collect observations received so far keyed by tool name.
        observations: dict[str, str] = {}
        for msg in messages:
            if isinstance(msg, ToolMessage) and msg.name:
                observations[msg.name] = str(msg.content)

        # Hop 1: Fetch unit price.
        if "lookup_plan_price" not in observations:
            ai = AIMessage(
                content=f"Thought: First look up the unit price for the {plan} plan.",
                tool_calls=[
                    {
                        "name": "lookup_plan_price",
                        "args": {"plan": plan},
                        "id": "call_price_1",
                        "type": "tool_call",
                    }
                ],
            )
            return ChatResult(generations=[ChatGeneration(message=ai)])

        # Hop 2: Fetch customer discount rate.
        if "lookup_customer_discount" not in observations:
            ai = AIMessage(
                content=f"Thought: Now look up the discount rate for {customer}.",
                tool_calls=[
                    {
                        "name": "lookup_customer_discount",
                        "args": {"customer": customer},
                        "id": "call_discount_2",
                        "type": "tool_call",
                    }
                ],
            )
            return ChatResult(generations=[ChatGeneration(message=ai)])

        # Final synthesis: both observations are grounded in ToolMessages.
        unit_price = float(observations["lookup_plan_price"])
        discount = float(observations["lookup_customer_discount"])
        total = quantity * unit_price * (1.0 - discount)
        pct = int(round(discount * 100))

        final_ai = AIMessage(
            content=(
                f"Final answer: {quantity} {plan} seats for {customer} cost "
                f"${total:.2f} (unit ${unit_price:.2f}, {pct}% discount)."
            )
        )
        return ChatResult(generations=[ChatGeneration(message=final_ai)])


def build_react_graph() -> Any:
    """Build a transparent ReAct agent graph using StateGraph + ToolNode."""
    tools = [lookup_plan_price, lookup_customer_discount]
    model = OfflineReActChatModel().bind_tools(tools)

    def reason_and_act(state: MessagesState) -> dict[str, list[BaseMessage]]:
        response = model.invoke(state["messages"])
        return {"messages": [response]}

    builder = StateGraph(MessagesState)
    builder.add_node("agent", reason_and_act)
    builder.add_node("tools", ToolNode(tools))
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", tools_condition)
    builder.add_edge("tools", "agent")
    return builder.compile()


def main() -> None:
    """Run the 2-hop ReAct quote agent offline and assert the full trace."""
    graph = build_react_graph()
    result = graph.invoke(
        {"messages": [HumanMessage(content="What is the total for 3 pro seats for acme?")]},
        config={"recursion_limit": 12},
    )

    for idx, msg in enumerate(result["messages"]):
        role = type(msg).__name__
        if isinstance(msg, AIMessage) and msg.tool_calls:
            names = [tc["name"] for tc in msg.tool_calls]
            print(f"Step {idx} | {role}: {msg.content} | tool_calls={names}")
        else:
            print(f"Step {idx} | {role}: {msg.content}")

    tool_messages = [m for m in result["messages"] if isinstance(m, ToolMessage)]
    final_text = str(result["messages"][-1].content)

    assert len(tool_messages) == 2
    assert [m.name for m in tool_messages] == [
        "lookup_plan_price",
        "lookup_customer_discount",
    ]
    assert "$117.60" in final_text
    print("\nVerified 2 tool calls and grounded quote $117.60.")


if __name__ == "__main__":
    main()
