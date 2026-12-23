"""Lesson 07 — Tool Error Handling (Offline Runnable Example).

Demonstrates:
1. LLM self-correction loop via ``ToolMessage(status="error")``.
2. Selective ``handle_tool_errors`` callable catching ``ValueError`` while letting
   fatal ``RuntimeError`` propagate (fail-fast).
3. Static string fallback mode (``handle_tool_errors="..."``).
4. Bounded retry middleware via ``wrap_tool_call`` for transient ``TimeoutError``.

Requires: ``langgraph>=1.0.0``, ``langchain>=1.0.0``, ``langchain-core>=1.0.0``.
Runs completely offline with a deterministic fake chat model (no API keys needed).
"""

from __future__ import annotations

import re
from typing import Any, Callable, Sequence

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, AnyMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import Runnable
from langchain_core.tools import BaseTool, tool
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from pydantic import BaseModel, Field

_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_FLAKY_ATTEMPTS = 0


@tool
def search_flights_by_date(departure_date: str) -> str:
    """Search flights for a departure date. Requires strict ISO format YYYY-MM-DD."""
    if not _ISO_DATE_RE.match(departure_date):
        raise ValueError(f"Expected YYYY-MM-DD, got {departure_date!r}")
    return f"Flights on {departure_date}: 3 available (from $420)."


@tool
def fatal_db_tool(query: str) -> str:
    """Simulated fatal configuration error that must NOT be silently swallowed."""
    raise RuntimeError("Database credential missing")


@tool
def flaky_quote(sku: str) -> str:
    """Simulated flaky read-only tool that times out once, then succeeds."""
    global _FLAKY_ATTEMPTS
    _FLAKY_ATTEMPTS += 1
    if _FLAKY_ATTEMPTS == 1:
        raise TimeoutError("Upstream pricing API timed out")
    return f"Quote succeeded on attempt {_FLAKY_ATTEMPTS}: $99.00"


def handle_value_error(error: ValueError) -> str:
    """Selective handler: guide LLM on ValueError; let other exceptions propagate."""
    return f"Invalid input: {error}. Please retry with ISO format YYYY-MM-DD."


def make_retry_wrapper(
    max_retries: int = 2,
) -> Callable[[Any, Callable[[Any], Any]], Any]:
    """Bounded retry hook for transient TimeoutError on idempotent tools."""

    def wrapper(request: Any, execute: Callable[[Any], Any]) -> Any:
        for attempt in range(max_retries + 1):
            try:
                return execute(request)
            except TimeoutError as exc:
                if attempt == max_retries:
                    tc = request.tool_call
                    return ToolMessage(
                        content=f"Temporary timeout after {attempt + 1} attempts: {exc}",
                        tool_call_id=tc["id"],
                        name=tc["name"],
                        status="error",
                    )
        raise RuntimeError("Unreachable retry state")

    return wrapper


class SelfCorrectingFakeChatModel(BaseChatModel):
    """Fake model that passes a bad date first, reads the error, then corrects it."""

    bound_tool_names: list[str] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "self-correcting-fake-model"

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

        if not tool_msgs:
            # Turn 1: intentionally emit wrong date format.
            ai = AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "search_flights_by_date",
                        "args": {"departure_date": "12/22/2026"},
                        "id": "call_try_1",
                        "type": "tool_call",
                    }
                ],
            )
            return ChatResult(generations=[ChatGeneration(message=ai)])

        last_tm = tool_msgs[-1]
        if last_tm.status == "error":
            # Turn 2: self-correct to ISO YYYY-MM-DD based on error ToolMessage hint.
            ai = AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "search_flights_by_date",
                        "args": {"departure_date": "2026-12-22"},
                        "id": "call_try_2",
                        "type": "tool_call",
                    }
                ],
            )
            return ChatResult(generations=[ChatGeneration(message=ai)])

        return ChatResult(
            generations=[
                ChatGeneration(message=AIMessage(content=f"Found flights: {last_tm.content}"))
            ]
        )


def run_demo() -> None:
    """Exercise all error-handling modes offline with assertions."""
    # 1. Self-correction loop inside StateGraph
    print("=== 1. LLM Self-Correction Loop ===")
    bound = SelfCorrectingFakeChatModel().bind_tools([search_flights_by_date])

    def model_node(state: MessagesState) -> dict[str, list[AnyMessage]]:
        return {"messages": [bound.invoke(state["messages"])]}

    graph = StateGraph(MessagesState)
    graph.add_node("model", model_node)
    graph.add_node("tools", ToolNode([search_flights_by_date], handle_tool_errors=handle_value_error))
    graph.add_edge(START, "model")
    graph.add_conditional_edges("model", tools_condition)
    graph.add_edge("tools", "model")
    app = graph.compile()

    result = app.invoke({"messages": [HumanMessage(content="Find flights for December 22, 2026.")]})
    tms = [m for m in result["messages"] if isinstance(m, ToolMessage)]
    print(f"[Turn 1] ToolMessage(status={tms[0].status!r}): {tms[0].content}")
    print(f"[Turn 2] ToolMessage(status={tms[1].status!r}): {tms[1].content}")
    print(f"Final AIMessage: {result['messages'][-1].content}")
    assert len(tms) == 2
    assert tms[0].status == "error"
    assert tms[1].status == "success"
    assert "2026-12-22" in str(result["messages"][-1].content)

    # 2. Selective fail-fast: RuntimeError is NOT caught by handle_value_error
    print("\n=== 2. Selective Fail-Fast (Fatal Exception Propagates) ===")
    selective_node = ToolNode([fatal_db_tool], handle_tool_errors=handle_value_error)
    fatal_call = AIMessage(
        content="",
        tool_calls=[{"name": "fatal_db_tool", "args": {"query": "SELECT 1"}, "id": "call_db", "type": "tool_call"}],
    )
    propagated = False
    try:
        selective_node.invoke({"messages": [fatal_call]})
    except RuntimeError as exc:
        propagated = True
        print(f"Caught expected fatal RuntimeError: {exc}")
    assert propagated, "Expected fatal RuntimeError to propagate instead of being swallowed."

    # 3. Static string fallback mode
    print("\n=== 3. Static String Fallback Mode ===")
    static_node = ToolNode(
        [fatal_db_tool],
        handle_tool_errors="Service temporarily unavailable. Please try again later.",
    )
    fallback_out = static_node.invoke({"messages": [fatal_call]})
    fb_msg = fallback_out["messages"][0]
    print(f"ToolMessage(status={fb_msg.status!r}): {fb_msg.content}")
    assert fb_msg.status == "error"
    assert fb_msg.content == "Service temporarily unavailable. Please try again later."

    # 4. Bounded retry wrapper recovering from transient TimeoutError
    print("\n=== 4. Bounded Retry Wrapper (Transient TimeoutError) ===")
    global _FLAKY_ATTEMPTS
    _FLAKY_ATTEMPTS = 0
    retry_node = ToolNode(
        [flaky_quote],
        handle_tool_errors=False,
        wrap_tool_call=make_retry_wrapper(max_retries=2),
    )
    retry_call = AIMessage(
        content="",
        tool_calls=[{"name": "flaky_quote", "args": {"sku": "PRO"}, "id": "call_flaky", "type": "tool_call"}],
    )
    retry_out = retry_node.invoke({"messages": [retry_call]})
    ok_msg = retry_out["messages"][0]
    print(f"Total attempts for flaky_quote: {_FLAKY_ATTEMPTS}")
    print(f"ToolMessage(status={ok_msg.status!r}): {ok_msg.content}")
    assert _FLAKY_ATTEMPTS == 2
    assert ok_msg.status == "success"
    print("All assertions passed!")


if __name__ == "__main__":
    run_demo()
