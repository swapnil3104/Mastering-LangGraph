"""Offline examples of mocking @tool functions and injecting faults in LangGraph.

Demonstrates dependency injection, call spies, transient failure simulation,
and ``ToolNode`` error-handling verification without calling real external APIs.

Run:
    python 14-testing-and-observability/04-mocking-tools/code/01_mocking_tools.py
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated, Any
from unittest.mock import MagicMock
from typing_extensions import TypedDict

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition


class ToolTestState(TypedDict):
    """State carrying conversation messages for tool mocking tests."""

    messages: Annotated[list[BaseMessage], add_messages]


def make_weather_tool(fetcher: Callable[[str], dict[str, Any]]):
    """Factory that wraps an injectable weather client in a LangChain @tool."""

    @tool
    def get_weather(city: str) -> str:
        """Fetch current weather summary for a city."""
        data = fetcher(city)
        return f"{data['city']}: {data['temp_c']}C, {data['condition']}"

    return get_weather


def build_tool_graph(tools: list[Any], model_reply: Callable[[list[BaseMessage]], AIMessage]):
    """Create a minimal graph pairing a fake model callback with ToolNode."""

    def model_node(state: ToolTestState) -> dict[str, list[BaseMessage]]:
        return {"messages": [model_reply(state["messages"])]}

    builder = StateGraph(ToolTestState)
    builder.add_node("model", model_node)
    builder.add_node("tools", ToolNode(tools, handle_tool_errors=True))

    builder.add_edge(START, "model")
    builder.add_conditional_edges("model", tools_condition, {"tools": "tools", END: END})
    builder.add_edge("tools", "model")
    return builder.compile()


def test_mock_tool_via_dependency_injection() -> None:
    """Use unittest.mock.MagicMock to spy on injected tool arguments and return data."""
    mock_fetcher = MagicMock(
        return_value={"city": "Tokyo", "temp_c": 21, "condition": "clear"}
    )
    weather_tool = make_weather_tool(mock_fetcher)

    def fake_model(messages: list[BaseMessage]) -> AIMessage:
        if any(isinstance(m, ToolMessage) for m in messages):
            return AIMessage(content=f"Forecast -> {messages[-1].content}")
        return AIMessage(
            content="",
            tool_calls=[{"id": "w1", "name": "get_weather", "args": {"city": "Tokyo"}}],
        )

    graph = build_tool_graph([weather_tool], fake_model)
    result = graph.invoke({"messages": [HumanMessage(content="Weather in Tokyo?")]})

    mock_fetcher.assert_called_once_with("Tokyo")
    assert result["messages"][-1].content == "Forecast -> Tokyo: 21C, clear"


def test_tool_node_handles_external_timeout_gracefully() -> None:
    """Simulate a network timeout and confirm ToolNode returns an error ToolMessage."""
    def failing_fetcher(city: str) -> dict[str, Any]:
        raise TimeoutError(f"Weather API timed out for {city}")

    weather_tool = make_weather_tool(failing_fetcher)

    def fake_model(messages: list[BaseMessage]) -> AIMessage:
        tool_msgs = [m for m in messages if isinstance(m, ToolMessage)]
        if tool_msgs:
            return AIMessage(content="Service temporarily unavailable; please retry.")
        return AIMessage(
            content="",
            tool_calls=[{"id": "w2", "name": "get_weather", "args": {"city": "Berlin"}}],
        )

    graph = build_tool_graph([weather_tool], fake_model)
    result = graph.invoke({"messages": [HumanMessage(content="Weather in Berlin?")]})

    tool_messages = [m for m in result["messages"] if isinstance(m, ToolMessage)]
    assert len(tool_messages) == 1
    assert "timed out" in tool_messages[0].content.lower()
    assert tool_messages[0].status == "error"
    assert "unavailable" in result["messages"][-1].content.lower()


def test_flaky_tool_recovers_on_retry() -> None:
    """Verify fake stateful dependency fails once then succeeds on second call."""
    attempts = {"count": 0}

    def flaky_fetcher(city: str) -> dict[str, Any]:
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise ConnectionError("transient 503 error")
        return {"city": city, "temp_c": 18, "condition": "cloudy"}

    weather_tool = make_weather_tool(flaky_fetcher)

    def retrying_model(messages: list[BaseMessage]) -> AIMessage:
        tool_msgs = [m for m in messages if isinstance(m, ToolMessage)]
        if not tool_msgs:
            return AIMessage(
                content="",
                tool_calls=[{"id": "r1", "name": "get_weather", "args": {"city": "London"}}],
            )
        if tool_msgs[-1].status == "error" and len(tool_msgs) == 1:
            return AIMessage(
                content="",
                tool_calls=[{"id": "r2", "name": "get_weather", "args": {"city": "London"}}],
            )
        return AIMessage(content=f"Recovered -> {tool_msgs[-1].content}")

    graph = build_tool_graph([weather_tool], retrying_model)
    result = graph.invoke({"messages": [HumanMessage(content="Weather in London?")]})

    assert attempts["count"] == 2
    assert result["messages"][-1].content == "Recovered -> London: 18C, cloudy"


def main() -> None:
    """Run all offline tool mocking tests."""
    tests = [
        test_mock_tool_via_dependency_injection,
        test_tool_node_handles_external_timeout_gracefully,
        test_flaky_tool_recovers_on_retry,
    ]
    for fn in tests:
        fn()
        print(f"PASS: {fn.__name__}")
    print(f"All {len(tests)} tool mocking tests passed.")


if __name__ == "__main__":
    main()
