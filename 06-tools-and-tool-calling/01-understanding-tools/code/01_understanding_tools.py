"""Lesson 01 — Understanding Tools (Offline Runnable Example).

Demonstrates:
1. Defining typed tools with ``@tool`` and inspecting generated JSON Schemas.
2. Binding tools to a chat model via ``bind_tools()``.
3. Observing that the LLM only *emits* ``AIMessage.tool_calls`` (never executes code).
4. Executing tool calls manually and via ``tool.invoke(tool_call)``.
5. Maintaining strict ``tool_call_id`` correlation with ``ToolMessage``.

Requires: ``langgraph>=1.0.0``, ``langchain>=1.0.0``, ``langchain-core>=1.0.0``.
Runs completely offline with a deterministic fake chat model (no API keys needed).
"""

from __future__ import annotations

from typing import Any, Callable, Literal, Sequence

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import Runnable
from langchain_core.tools import BaseTool, tool
from pydantic import BaseModel, Field


@tool
def lookup_airport_code(city: str) -> str:
    """Look up the primary IATA airport code(s) for a supported city.

    Args:
        city: Full city name, for example 'Tokyo', 'London', or 'New York'.
    """
    codes = {
        "tokyo": "HND / NRT",
        "london": "LHR / LGW",
        "new york": "JFK / EWR / LGA",
    }
    return codes.get(city.strip().lower(), f"Unknown airport code for {city}")


@tool
def convert_currency(
    amount: float,
    from_currency: Literal["USD", "EUR", "JPY"],
    to_currency: Literal["USD", "EUR", "JPY"],
) -> str:
    """Convert an amount between USD, EUR, and JPY using fixed demo rates.

    Args:
        amount: Positive monetary amount to convert.
        from_currency: Three-letter ISO source currency code.
        to_currency: Three-letter ISO target currency code.
    """
    usd_rates = {"USD": 1.0, "EUR": 0.92, "JPY": 150.0}
    in_usd = amount / usd_rates[from_currency]
    converted = in_usd * usd_rates[to_currency]
    return f"{amount:.2f} {from_currency} = {converted:.2f} {to_currency}"


class OfflineToolChatModel(BaseChatModel):
    """Deterministic fake chat model that simulates tool-calling handshakes."""

    bound_tool_names: list[str] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "offline-tool-chat-model"

    def bind_tools(
        self,
        tools: Sequence[dict[str, Any] | type[BaseModel] | Callable[..., Any] | BaseTool],
        *,
        tool_choice: str | None = None,
        **kwargs: Any,
    ) -> Runnable[Any, AIMessage]:
        names: list[str] = []
        for item in tools:
            if isinstance(item, BaseTool):
                names.append(item.name)
            elif hasattr(item, "__name__"):
                names.append(str(item.__name__))
            elif isinstance(item, dict) and "name" in item:
                names.append(str(item["name"]))
        return self.model_copy(update={"bound_tool_names": names})

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        last = messages[-1]

        # Turn 2: after tool result arrives, synthesize a final response.
        if isinstance(last, ToolMessage):
            if last.name == "lookup_airport_code":
                text = f"The main IATA airport codes for Tokyo are {last.content}."
            elif last.name == "convert_currency":
                text = f"Here is the conversion result: {last.content}."
            else:
                text = f"Tool returned: {last.content}"
            return ChatResult(generations=[ChatGeneration(message=AIMessage(content=text))])

        # Turn 1: inspect user query and emit a structured tool_call.
        if isinstance(last, HumanMessage):
            query = str(last.content).lower()
            if "airport" in query and "lookup_airport_code" in self.bound_tool_names:
                ai_msg = AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": "lookup_airport_code",
                            "args": {"city": "Tokyo"},
                            "id": "call_airport_1",
                            "type": "tool_call",
                        }
                    ],
                )
                return ChatResult(generations=[ChatGeneration(message=ai_msg)])

            if "convert" in query and "convert_currency" in self.bound_tool_names:
                ai_msg = AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": "convert_currency",
                            "args": {"amount": 100.0, "from_currency": "USD", "to_currency": "JPY"},
                            "id": "call_fx_1",
                            "type": "tool_call",
                        }
                    ],
                )
                return ChatResult(generations=[ChatGeneration(message=ai_msg)])

        return ChatResult(
            generations=[
                ChatGeneration(message=AIMessage(content="No tool required for this query."))
            ]
        )


def inspect_tool_schema(t: BaseTool) -> dict[str, Any]:
    """Return the JSON Schema generated from a tool's signature and Pydantic model."""
    assert t.args_schema is not None, f"Tool {t.name} must have an args_schema."
    return t.args_schema.model_json_schema()


def run_demo() -> None:
    """Run an end-to-end offline tool-calling handshake."""
    tools: list[BaseTool] = [lookup_airport_code, convert_currency]
    tool_map = {t.name: t for t in tools}

    # 1. Inspect tool metadata & generated schema.
    airport_schema = inspect_tool_schema(lookup_airport_code)
    print("=== Tool Schema Inspection ===")
    print(f"Tool name: {lookup_airport_code.name}")
    print(f"Description: {lookup_airport_code.description.splitlines()[0]}")
    print(f"JSON Schema required: {airport_schema.get('required', [])}")
    print(f"JSON Schema properties: {list(airport_schema.get('properties', {}).keys())}")
    assert "city" in airport_schema["required"]

    # 2. Bind tools to the chat model (does NOT execute tools).
    model = OfflineToolChatModel().bind_tools(tools)

    # 3. Turn 1 — model emits structured tool_call.
    conversation: list[BaseMessage] = [HumanMessage(content="What is the airport code for Tokyo?")]
    ai_turn_1 = model.invoke(conversation)
    print("\n=== Turn 1: Model emits tool_call ===")
    print(f"AIMessage.content: {ai_turn_1.content!r}")
    print(f"AIMessage.tool_calls: {ai_turn_1.tool_calls}")
    assert len(ai_turn_1.tool_calls) == 1
    tc = ai_turn_1.tool_calls[0]
    conversation.append(ai_turn_1)

    # 4. Application executes the tool and correlates tool_call_id via ToolMessage.
    # Passing the full ToolCall dict returns a ToolMessage automatically.
    selected_tool = tool_map[tc["name"]]
    tool_msg = selected_tool.invoke(tc)
    print("\n=== Tool Execution -> ToolMessage ===")
    print(
        f"ToolMessage(name={tool_msg.name!r}, tool_call_id={tool_msg.tool_call_id!r}, "
        f"status={tool_msg.status!r}, content={tool_msg.content!r})"
    )
    assert isinstance(tool_msg, ToolMessage)
    assert tool_msg.tool_call_id == tc["id"]
    assert tool_msg.content == "HND / NRT"
    conversation.append(tool_msg)

    # 5. Turn 2 — model synthesizes the final response from the ToolMessage.
    ai_turn_2 = model.invoke(conversation)
    print("\n=== Turn 2: Model synthesizes final answer ===")
    print(f"Final AIMessage: {ai_turn_2.content}")
    assert not ai_turn_2.tool_calls
    assert "HND / NRT" in str(ai_turn_2.content)

    # 6. Quick manual ToolMessage demonstration for convert_currency.
    fx_raw = convert_currency.invoke({"amount": 10.0, "from_currency": "USD", "to_currency": "EUR"})
    assert fx_raw == "10.00 USD = 9.20 EUR"
    manual_tm = ToolMessage(content=fx_raw, tool_call_id="manual_1", name="convert_currency")
    assert manual_tm.tool_call_id == "manual_1"
    print("\nAll assertions passed!")


if __name__ == "__main__":
    run_demo()
