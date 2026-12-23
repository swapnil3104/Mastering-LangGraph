"""Lesson 05: Agent Loops — Soft Budgets, Cycle Detection & recursion_limit.

Demonstrates three defense-in-depth loop termination layers in LangGraph >=1.0.0:
1. Soft iteration budget (`iterations >= max_iterations`) -> graceful fallback.
2. Duplicate tool-call cycle detection (`(name, canonical_args)`) -> early exit.
3. Hard runtime circuit breaker (`recursion_limit`) -> `GraphRecursionError`.

Runs completely offline using deterministic fake chat models.
"""

from __future__ import annotations

import json
import operator
from typing import Annotated, Any, Literal

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.tools import tool
from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode


# ---------------------------------------------------------------------------
# State and helpers
# ---------------------------------------------------------------------------
class LoopState(MessagesState):
    """State tracking loop iterations, seen tool fingerprints, and stop reason."""

    iterations: int
    max_iterations: int
    stop_reason: str
    seen_calls: Annotated[list[str], operator.add]


def fingerprint(tool_call: dict[str, Any]) -> str:
    """Create a canonical key invariant to dict key ordering."""
    args_json = json.dumps(tool_call.get("args", {}), sort_keys=True)
    return f"{tool_call['name']}:{args_json}"


@tool
def search_kb(query: str) -> str:
    """Search an offline knowledge base stub."""
    return f"No definitive match for '{query}'."


# ---------------------------------------------------------------------------
# Misbehaving fake models to test loop guards
# ---------------------------------------------------------------------------
class NeverEndingUniqueModel(BaseChatModel):
    """Always requests a brand-new query so only a budget stops it."""

    @property
    def _llm_type(self) -> str:
        return "never-ending-unique-model"

    def bind_tools(self, tools: Any, **kwargs: Any) -> NeverEndingUniqueModel:
        return self

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        attempt = sum(1 for m in messages if isinstance(m, AIMessage)) + 1
        ai = AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "search_kb",
                    "args": {"query": f"attempt-{attempt}"},
                    "id": f"call_u_{attempt}",
                    "type": "tool_call",
                }
            ],
        )
        return ChatResult(generations=[ChatGeneration(message=ai)])


class RepeatingCallModel(BaseChatModel):
    """Repeats the exact same tool call forever to test cycle detection."""

    @property
    def _llm_type(self) -> str:
        return "repeating-call-model"

    def bind_tools(self, tools: Any, **kwargs: Any) -> RepeatingCallModel:
        return self

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        attempt = sum(1 for m in messages if isinstance(m, AIMessage)) + 1
        ai = AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "search_kb",
                    "args": {"query": "timeout"},
                    "id": f"call_dup_{attempt}",
                    "type": "tool_call",
                }
            ],
        )
        return ChatResult(generations=[ChatGeneration(message=ai)])


# ---------------------------------------------------------------------------
# Guarded graph builder
# ---------------------------------------------------------------------------
def build_guarded_loop(model: BaseChatModel) -> Any:
    """Build a loop guarded by soft iteration cap + duplicate-call detection."""
    tools = [search_kb]
    bound_model = model.bind_tools(tools)
    tool_node = ToolNode(tools)

    def agent_node(state: LoopState) -> dict[str, Any]:
        response = bound_model.invoke(state["messages"])
        return {
            "messages": [response],
            "iterations": state.get("iterations", 0) + 1,
        }

    def loop_guard(state: LoopState) -> Literal["tools", "fallback_budget", "fallback_dup", "__end__"]:
        last = state["messages"][-1]
        if not isinstance(last, AIMessage) or not last.tool_calls:
            return END

        seen = set(state.get("seen_calls", []))
        if any(fingerprint(tc) in seen for tc in last.tool_calls):
            return "fallback_dup"

        if state.get("iterations", 0) >= state.get("max_iterations", 3):
            return "fallback_budget"

        return "tools"

    def run_tools_node(state: LoopState) -> dict[str, Any]:
        last = state["messages"][-1]
        new_fps = (
            [fingerprint(tc) for tc in last.tool_calls]
            if isinstance(last, AIMessage)
            else []
        )
        result = tool_node.invoke({"messages": state["messages"]})
        return {"messages": result["messages"], "seen_calls": new_fps}

    def make_fallback(reason: str) -> Any:
        def fallback_node(state: LoopState) -> dict[str, Any]:
            msg = (
                f"Stopped safely ({reason}) after {state['iterations']} iterations."
            )
            return {"messages": [AIMessage(content=msg)], "stop_reason": reason}

        return fallback_node

    builder = StateGraph(LoopState)
    builder.add_node("agent", agent_node)
    builder.add_node("tools", run_tools_node)
    builder.add_node("fallback_budget", make_fallback("max_iterations_reached"))
    builder.add_node("fallback_dup", make_fallback("duplicate_tool_call"))

    builder.add_edge(START, "agent")
    builder.add_conditional_edges(
        "agent",
        loop_guard,
        {
            "tools": "tools",
            "fallback_budget": "fallback_budget",
            "fallback_dup": "fallback_dup",
            END: END,
        },
    )
    builder.add_edge("tools", "agent")
    builder.add_edge("fallback_budget", END)
    builder.add_edge("fallback_dup", END)
    return builder.compile()


def build_unguarded_loop() -> Any:
    """Deliberately unguarded graph used to demonstrate GraphRecursionError."""
    tools = [search_kb]
    bound = NeverEndingUniqueModel().bind_tools(tools)

    def agent(state: MessagesState) -> dict[str, list[BaseMessage]]:
        return {"messages": [bound.invoke(state["messages"])]}

    builder = StateGraph(MessagesState)
    builder.add_node("agent", agent)
    builder.add_node("tools", ToolNode(tools))
    builder.add_edge(START, "agent")
    builder.add_edge("agent", "tools")
    builder.add_edge("tools", "agent")
    return builder.compile()


def main() -> None:
    """Verify soft budget, duplicate detection, and recursion_limit offline."""
    print("=== 1. Soft Budget Exit (max_iterations=3) ===")
    budget_graph = build_guarded_loop(NeverEndingUniqueModel())
    res_budget = budget_graph.invoke(
        {
            "messages": [HumanMessage(content="Keep searching")],
            "iterations": 0,
            "max_iterations": 3,
            "stop_reason": "",
            "seen_calls": [],
        },
        config={"recursion_limit": 20},
    )
    print("Stop reason:", res_budget["stop_reason"])
    print(f"Iterations: {res_budget['iterations']} | Final: {res_budget['messages'][-1].content}")
    assert res_budget["stop_reason"] == "max_iterations_reached"
    assert res_budget["iterations"] == 3

    print("\n=== 2. Duplicate Call / Cycle Exit ===")
    dup_graph = build_guarded_loop(RepeatingCallModel())
    res_dup = dup_graph.invoke(
        {
            "messages": [HumanMessage(content="Find timeout fix")],
            "iterations": 0,
            "max_iterations": 5,
            "stop_reason": "",
            "seen_calls": [],
        },
        config={"recursion_limit": 20},
    )
    print("Stop reason:", res_dup["stop_reason"])
    print(f"Iterations: {res_dup['iterations']} | Final: {res_dup['messages'][-1].content}")
    assert res_dup["stop_reason"] == "duplicate_tool_call"
    assert res_dup["iterations"] == 2

    print("\n=== 3. Hard Runtime Safety Net (GraphRecursionError) ===")
    unguarded = build_unguarded_loop()
    caught = False
    try:
        unguarded.invoke(
            {"messages": [HumanMessage(content="Loop forever")]},
            config={"recursion_limit": 4},
        )
    except GraphRecursionError as exc:
        caught = True
        print(f"Caught GraphRecursionError as expected: {exc}")
    assert caught, "Expected GraphRecursionError when recursion_limit=4"

    print("\nAll assertions passed.")


if __name__ == "__main__":
    main()
