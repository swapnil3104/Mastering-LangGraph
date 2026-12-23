"""Lesson 01: Agent Fundamentals — Deterministic Workflow vs. Minimal Agent.

Demonstrates the core distinction between:
1. A deterministic workflow (`START -> lookup -> summarize -> END`), where
   application code controls every step.
2. A minimal AI agent (`START -> agent <-> tools -> END`), where the model
   dynamically decides whether to call a tool or stop.

Runs completely offline using a deterministic fake `BaseChatModel` (no API keys
or network access required). Built on current LangGraph >=1.0.0 primitives
(`StateGraph`, `MessagesState`, `ToolNode`, `tools_condition`).
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.tools import tool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition


# ---------------------------------------------------------------------------
# Shared domain data and tool
# ---------------------------------------------------------------------------
SERVICE_HEALTH: dict[str, str] = {
    "payments": "healthy (latency 18ms)",
    "search": "degraded (latency 420ms)",
    "billing": "healthy (latency 24ms)",
}


@tool
def get_service_status(service: str) -> str:
    """Return the current health status for a named backend service."""
    key = service.strip().lower()
    return SERVICE_HEALTH.get(key, f"unknown service '{service}'")


# ---------------------------------------------------------------------------
# 1. Deterministic workflow state and nodes
# ---------------------------------------------------------------------------
class WorkflowState(TypedDict):
    """Explicit state for the fixed-path health report workflow."""

    service: str
    status: str
    summary: str
    trace: Annotated[list[str], operator.add]


def lookup_node(state: WorkflowState) -> dict[str, Any]:
    """Always look up the requested service status."""
    status = get_service_status.invoke({"service": state["service"]})
    return {"status": status, "trace": ["lookup"]}


def summarize_node(state: WorkflowState) -> dict[str, Any]:
    """Always format the looked-up status into a summary line."""
    return {
        "summary": f"Service {state['service']} is {state['status']}.",
        "trace": ["summarize"],
    }


def build_workflow() -> Any:
    """Compile a linear, deterministic workflow graph."""
    builder = StateGraph(WorkflowState)
    builder.add_node("lookup", lookup_node)
    builder.add_node("summarize", summarize_node)
    builder.add_edge(START, "lookup")
    builder.add_edge("lookup", "summarize")
    builder.add_edge("summarize", END)
    return builder.compile()


# ---------------------------------------------------------------------------
# 2. Deterministic offline chat model for the minimal agent
# ---------------------------------------------------------------------------
class OfflineHealthChatModel(BaseChatModel):
    """Fake chat model that decides whether to call `get_service_status`.

    - If the prompt names a known service and no `ToolMessage` observation has
      arrived yet, it emits a tool call for `get_service_status`.
    - Once a `ToolMessage` is present, it summarizes the observation and stops.
    - If no known service is mentioned, it replies directly without tools.
    """

    @property
    def _llm_type(self) -> str:
        return "offline-health-chat-model"

    def bind_tools(self, tools: Any, **kwargs: Any) -> OfflineHealthChatModel:
        """Accept tool binding for interface compatibility."""
        return self

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        last_msg = messages[-1]

        # Observation arrived -> synthesize final answer and stop looping.
        if isinstance(last_msg, ToolMessage):
            reply = AIMessage(content=f"Status check complete: {last_msg.content}.")
            return ChatResult(generations=[ChatGeneration(message=reply)])

        # Inspect latest human message to decide whether a tool call is needed.
        prompt = ""
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage):
                prompt = str(msg.content).lower()
                break

        for service_name in SERVICE_HEALTH:
            if service_name in prompt:
                reply = AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": "get_service_status",
                            "args": {"service": service_name},
                            "id": f"call_{service_name}_1",
                            "type": "tool_call",
                        }
                    ],
                )
                return ChatResult(generations=[ChatGeneration(message=reply)])

        reply = AIMessage(
            content="I can check service health when you name a service."
        )
        return ChatResult(generations=[ChatGeneration(message=reply)])


def build_minimal_agent() -> Any:
    """Compile a minimal ReAct-style agent loop using LangGraph 1.x primitives."""
    tools = [get_service_status]
    model = OfflineHealthChatModel().bind_tools(tools)

    def agent_node(state: MessagesState) -> dict[str, list[BaseMessage]]:
        response = model.invoke(state["messages"])
        return {"messages": [response]}

    builder = StateGraph(MessagesState)
    builder.add_node("agent", agent_node)
    builder.add_node("tools", ToolNode(tools))
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", tools_condition)
    builder.add_edge("tools", "agent")
    return builder.compile()


def main() -> None:
    """Run workflow and minimal agent comparisons offline."""
    print("=== 1. Deterministic Workflow ===")
    workflow = build_workflow()
    wf_result = workflow.invoke({"service": "payments", "status": "", "summary": "", "trace": []})
    print("Workflow trace:", wf_result["trace"])
    print("Workflow output:", wf_result["summary"])
    assert wf_result["trace"] == ["lookup", "summarize"]
    assert "healthy (latency 18ms)" in wf_result["summary"]

    print("\n=== 2. Minimal Agent (tool needed) ===")
    agent = build_minimal_agent()
    res_tool = agent.invoke(
        {"messages": [HumanMessage(content="What is the status of payments?")]},
        config={"recursion_limit": 10},
    )
    msg_types_tool = [type(m).__name__ for m in res_tool["messages"]]
    print("Message types:", msg_types_tool)
    print("Final answer:", res_tool["messages"][-1].content)
    assert msg_types_tool == ["HumanMessage", "AIMessage", "ToolMessage", "AIMessage"]
    assert "healthy (latency 18ms)" in str(res_tool["messages"][-1].content)

    print("\n=== 3. Minimal Agent (no tool needed) ===")
    res_direct = agent.invoke(
        {"messages": [HumanMessage(content="Hello, what can you do?")]},
        config={"recursion_limit": 10},
    )
    msg_types_direct = [type(m).__name__ for m in res_direct["messages"]]
    print("Message types:", msg_types_direct)
    print("Final answer:", res_direct["messages"][-1].content)
    assert msg_types_direct == ["HumanMessage", "AIMessage"]
    assert "name a service" in str(res_direct["messages"][-1].content)

    print("\nAll assertions passed.")


if __name__ == "__main__":
    main()
