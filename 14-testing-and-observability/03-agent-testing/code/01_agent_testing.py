"""Offline agent testing with scripted fake model responses and trajectory checks.

Shows how to test a tool-calling LangGraph agent loop deterministically:
asserting exact node trajectories, tool call arguments, loop termination, and
recursion-limit safety without network calls or live LLM keys.

Run:
    python 14-testing-and-observability/03-agent-testing/code/01_agent_testing.py
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Annotated, Any
from typing_extensions import TypedDict

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition


class AgentState(TypedDict):
    """Message-based state for a tool-calling agent."""

    messages: Annotated[list[BaseMessage], add_messages]


class ScriptedFakeChatModel:
    """Deterministic chat model that replays pre-scripted AIMessage turns."""

    def __init__(self, responses: Sequence[AIMessage]) -> None:
        self._responses = list(responses)
        self._cursor = 0
        self.calls: list[list[BaseMessage]] = []

    def invoke(self, messages: list[BaseMessage]) -> AIMessage:
        """Record input messages and return the next scripted AIMessage."""
        self.calls.append(list(messages))
        if self._cursor >= len(self._responses):
            raise RuntimeError(
                f"ScriptedFakeChatModel exhausted after {len(self._responses)} calls"
            )
        reply = self._responses[self._cursor]
        self._cursor += 1
        return reply


@tool
def lookup_order(order_id: str) -> str:
    """Return a deterministic mock order status for testing."""
    db = {
        "ORD-100": "shipped (ETA: 2 days)",
        "ORD-200": "processing",
    }
    return db.get(order_id, "not_found")


@tool
def calculate_refund(amount: float, fee_percent: float = 0.0) -> str:
    """Compute net refund amount after an optional restocking fee."""
    net = round(amount * (1.0 - fee_percent / 100.0), 2)
    return f"{net:.2f}"


def build_testable_agent(model: ScriptedFakeChatModel, tools: Sequence[Any]):
    """Build a tool-calling StateGraph using an injected fake model."""

    def call_model(state: AgentState) -> dict[str, list[BaseMessage]]:
        return {"messages": [model.invoke(state["messages"])]}

    builder = StateGraph(AgentState)
    builder.add_node("agent", call_model)
    builder.add_node("tools", ToolNode(list(tools)))

    builder.add_edge(START, "agent")
    builder.add_conditional_edges(
        "agent",
        tools_condition,
        {"tools": "tools", END: END},
    )
    builder.add_edge("tools", "agent")
    return builder.compile(checkpointer=InMemorySaver())


def extract_tool_trajectory(messages: Sequence[BaseMessage]) -> list[str]:
    """Extract ordered tool call names from AIMessage history."""
    trajectory: list[str] = []
    for msg in messages:
        if isinstance(msg, AIMessage) and msg.tool_calls:
            for call in msg.tool_calls:
                trajectory.append(call["name"])
    return trajectory


def test_single_tool_trajectory() -> None:
    """Assert agent calls lookup_order once and synthesizes a final answer."""
    fake_llm = ScriptedFakeChatModel(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "call_1", "name": "lookup_order", "args": {"order_id": "ORD-100"}}
                ],
            ),
            AIMessage(content="Order ORD-100 is shipped (ETA: 2 days)."),
        ]
    )
    agent = build_testable_agent(fake_llm, [lookup_order, calculate_refund])
    config = {"configurable": {"thread_id": "agent-single"}}

    visited_nodes: list[str] = []
    for chunk in agent.stream(
        {"messages": [HumanMessage(content="Where is ORD-100?")]},
        config=config,
        stream_mode="updates",
    ):
        visited_nodes.extend(chunk.keys())

    final_state = agent.get_state(config).values
    trajectory = extract_tool_trajectory(final_state["messages"])

    assert visited_nodes == ["agent", "tools", "agent"]
    assert trajectory == ["lookup_order"]
    assert "shipped" in final_state["messages"][-1].content
    assert len(fake_llm.calls) == 2


def test_multi_tool_sequence_and_state() -> None:
    """Assert agent executes ordered multi-tool sequence and uses tool outputs."""
    fake_llm = ScriptedFakeChatModel(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "c1", "name": "lookup_order", "args": {"order_id": "ORD-200"}},
                    {
                        "id": "c2",
                        "name": "calculate_refund",
                        "args": {"amount": 100.0, "fee_percent": 10.0},
                    },
                ],
            ),
            AIMessage(content="Order ORD-200 is processing. Refund would be $90.00."),
        ]
    )
    agent = build_testable_agent(fake_llm, [lookup_order, calculate_refund])
    result = agent.invoke(
        {"messages": [HumanMessage(content="Check ORD-200 and refund for $100 with 10% fee")]},
        config={"configurable": {"thread_id": "agent-multi"}},
    )
    assert extract_tool_trajectory(result["messages"]) == [
        "lookup_order",
        "calculate_refund",
    ]
    tool_outputs = [m.content for m in result["messages"] if m.type == "tool"]
    assert tool_outputs == ["processing", "90.00"]


def test_recursion_limit_stops_runaway_loop() -> None:
    """Verify recursion_limit raises GraphRecursionError for endless tool loops."""
    looping_turns = [
        AIMessage(
            content="",
            tool_calls=[
                {"id": f"loop_{i}", "name": "lookup_order", "args": {"order_id": "ORD-100"}}
            ],
        )
        for i in range(10)
    ]
    agent = build_testable_agent(ScriptedFakeChatModel(looping_turns), [lookup_order])
    try:
        agent.invoke(
            {"messages": [HumanMessage(content="Keep checking forever")]},
            config={"configurable": {"thread_id": "agent-loop"}, "recursion_limit": 5},
        )
    except GraphRecursionError:
        return
    raise AssertionError("Expected GraphRecursionError for runaway tool loop")


def main() -> None:
    """Run all offline agent testing checks."""
    tests = [
        test_single_tool_trajectory,
        test_multi_tool_sequence_and_state,
        test_recursion_limit_stops_runaway_loop,
    ]
    for fn in tests:
        fn()
        print(f"PASS: {fn.__name__}")
    print(f"All {len(tests)} agent tests passed.")


if __name__ == "__main__":
    main()
