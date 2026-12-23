"""Lesson 05 — Multiple Tools (Offline Runnable Example).

Demonstrates:
1. Domain-namespaced multi-tool design (``flights_*``, ``weather_*``, ``fx_*``, ``hotels_*``).
2. Parallel fan-out of 3 independent read-only tool calls in a single turn.
3. Selective exclusion of an irrelevant 4th tool.
4. Safe aggregation of multiple ``ToolMessage``s keyed by ``name`` / ``tool_call_id``.

Requires: ``langgraph>=1.0.0``, ``langchain>=1.0.0``, ``langchain-core>=1.0.0``.
Runs completely offline with a deterministic fake chat model (no API keys needed).
"""

from __future__ import annotations

from typing import Any, Callable, Sequence

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, AnyMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import Runnable
from langchain_core.tools import BaseTool, tool
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from pydantic import BaseModel, Field


@tool
def flights_get_cheapest(origin: str, destination: str) -> str:
    """Return cheapest round-trip airfare. Do NOT use for hotels, FX, or weather."""
    return f"{origin} -> {destination}: $680 round-trip"


@tool
def weather_get_forecast(city: str) -> str:
    """Return a concise 3-day weather forecast for a city."""
    return f"{city}: 19C-23C, mostly clear"


@tool
def fx_get_rate(base: str, quote: str) -> str:
    """Return the exchange rate between two 3-letter ISO currency codes."""
    rates = {("USD", "JPY"): 150.0, ("USD", "EUR"): 0.92}
    rate = rates.get((base.upper(), quote.upper()), 1.0)
    return f"1 {base.upper()} = {rate:.2f} {quote.upper()}"


@tool
def hotels_get_average_rate(city: str) -> str:
    """Return average nightly hotel rate in USD. Only call when asked about lodging."""
    return f"{city} average hotel: $195/night"


class TripBriefingChatModel(BaseChatModel):
    """Fake chat model that fans out 3 parallel calls and aggregates results."""

    bound_tool_names: list[str] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "trip-briefing-fake-model"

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
        tool_msgs = [m for m in messages if isinstance(m, ToolMessage)]

        # Round 2: aggregate all ToolMessages keyed by tool name (order-independent!).
        if tool_msgs:
            by_name = {m.name: str(m.content) for m in tool_msgs if m.name}
            briefing = "\n".join(
                [
                    "Tokyo trip briefing:",
                    f"- Flights: {by_name.get('flights_get_cheapest', 'N/A')}",
                    f"- Weather: {by_name.get('weather_get_forecast', 'N/A')}",
                    f"- FX Rate: {by_name.get('fx_get_rate', 'N/A')}",
                ]
            )
            return ChatResult(generations=[ChatGeneration(message=AIMessage(content=briefing))])

        # Round 1: emit 3 relevant calls in parallel, skipping hotels_get_average_rate.
        calls = [
            {
                "name": "flights_get_cheapest",
                "args": {"origin": "SFO", "destination": "Tokyo"},
                "id": "call_fl_1",
                "type": "tool_call",
            },
            {
                "name": "weather_get_forecast",
                "args": {"city": "Tokyo"},
                "id": "call_wx_1",
                "type": "tool_call",
            },
            {
                "name": "fx_get_rate",
                "args": {"base": "USD", "quote": "JPY"},
                "id": "call_fx_1",
                "type": "tool_call",
            },
        ]
        return ChatResult(
            generations=[ChatGeneration(message=AIMessage(content="", tool_calls=calls))]
        )


def run_demo() -> None:
    """Run parallel multi-tool fan-out and assert correlation & aggregation."""
    tools: list[BaseTool] = [
        flights_get_cheapest,
        weather_get_forecast,
        fx_get_rate,
        hotels_get_average_rate,
    ]
    bound_model = TripBriefingChatModel().bind_tools(tools)

    def model_node(state: MessagesState) -> dict[str, list[AnyMessage]]:
        return {"messages": [bound_model.invoke(state["messages"])]}

    graph = StateGraph(MessagesState)
    graph.add_node("model", model_node)
    graph.add_node("tools", ToolNode(tools))
    graph.add_edge(START, "model")
    graph.add_conditional_edges("model", tools_condition)
    graph.add_edge("tools", "model")
    app = graph.compile()

    query = "Give me flights from SFO to Tokyo, Tokyo weather, and USD to JPY exchange rate."
    result = app.invoke({"messages": [HumanMessage(content=query)]})

    ai_round_1 = result["messages"][1]
    assert isinstance(ai_round_1, AIMessage)
    emitted_names = [tc["name"] for tc in ai_round_1.tool_calls]
    emitted_ids = {tc["id"] for tc in ai_round_1.tool_calls}

    tool_msgs = [m for m in result["messages"] if isinstance(m, ToolMessage)]
    returned_ids = {m.tool_call_id for m in tool_msgs}

    print("=== Parallel Multi-Tool Execution ===")
    print(f"Round 1 tool calls emitted: {emitted_names}")
    print(f"Returned ToolMessages: {len(tool_msgs)}")
    for tm in tool_msgs:
        print(f"  - [{tm.tool_call_id}] {tm.name}: {tm.content}")

    final_msg = result["messages"][-1]
    print("\n=== Final Aggregated Briefing ===")
    print(final_msg.content)
    hotel_called = any(m.name == "hotels_get_average_rate" for m in tool_msgs)
    print(f"Irrelevant tool 'hotels_get_average_rate' invoked? {hotel_called}")

    assert emitted_ids == returned_ids, "Every tool_call_id must have a matching ToolMessage."
    assert len(tool_msgs) == 3
    assert not hotel_called
    assert "$680 round-trip" in str(final_msg.content)
    assert "150.00 JPY" in str(final_msg.content)
    assert "19C-23C" in str(final_msg.content)
    print("All assertions passed!")


if __name__ == "__main__":
    run_demo()
