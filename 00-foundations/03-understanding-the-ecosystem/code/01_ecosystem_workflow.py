"""Offline ecosystem integration workflow (LangChain + LangGraph + LangSmith config).

Demonstrates how all three pillars of the ecosystem fit together without requiring
any external LLM API keys:
- Pillar 1 (LangChain Core): ``HumanMessage``, ``AIMessage``, and ``RunnableLambda``
  provide standardized message types and composable execution units.
- Pillar 2 (LangGraph v1.0): ``StateGraph``, ``MessagesState``, ``START``, ``END``,
  and ``InMemorySaver`` orchestrate stateful routing, looping/branching, and
  per-thread checkpoint persistence.
- Pillar 3 (LangSmith): Environment variables (``LANGSMITH_TRACING``,
  ``LANGSMITH_PROJECT``) toggle tracing transparently with zero graph code changes.

Run from the repository root:
    python 00-foundations/03-understanding-the-ecosystem/code/01_ecosystem_workflow.py
"""

from __future__ import annotations

import os
from typing import Any, Literal

try:
    from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
    from langchain_core.runnables import RunnableConfig, RunnableLambda
    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.graph import END, START, MessagesState, StateGraph
except ImportError as exc:  # pragma: no cover - graceful guidance when deps missing
    raise SystemExit(
        "Missing ecosystem dependencies. Install them with:\n"
        "  pip install -U langgraph langchain-core\n"
        f"Original import error: {exc}"
    ) from exc


class EcosystemState(MessagesState):
    """Shared graph state extending LangGraph's built-in ``MessagesState``.

    ``MessagesState`` already defines:
        messages: Annotated[list[AnyMessage], add_messages]

    We add lightweight metadata fields for routing and observability demos.
    """

    intent: str
    pillar_used: str


# Pillar 1 (LangChain Core): reusable, deterministic Runnable components.
def _normalize_text(text: str) -> str:
    """Normalize whitespace and casing for deterministic intent matching."""
    return " ".join(text.lower().split())


normalize_runnable: RunnableLambda[str, str] = RunnableLambda(_normalize_text)


def _extract_latest_human_text(messages: list[BaseMessage]) -> str:
    """Extract content from the most recent ``HumanMessage`` in state."""
    for message in reversed(messages):
        if isinstance(message, HumanMessage):
            return str(message.content)
    return ""


def classify_intent(state: EcosystemState) -> dict[str, Any]:
    """Node 1: classify user input using a LangChain ``RunnableLambda``."""
    raw_text = _extract_latest_human_text(state.get("messages", []))
    cleaned = normalize_runnable.invoke(raw_text)

    if any(word in cleaned for word in ("trace", "eval", "monitor", "latency", "langsmith")):
        intent = "observability"
    elif any(word in cleaned for word in ("loop", "state", "memory", "checkpoint", "langgraph")):
        intent = "orchestration"
    else:
        intent = "components"

    return {"intent": intent}


def route_by_intent(
    state: EcosystemState,
) -> Literal["langchain_node", "langgraph_node", "langsmith_node"]:
    """Conditional edge router mapping classified intent to a pillar node."""
    intent = state.get("intent", "components")
    if intent == "orchestration":
        return "langgraph_node"
    if intent == "observability":
        return "langsmith_node"
    return "langchain_node"


def langchain_node(state: EcosystemState) -> dict[str, Any]:
    """Respond with guidance on LangChain components (Pillar 1)."""
    reply = (
        "[LangChain] Use langchain-core models, messages, prompts, and Runnables "
        "to build standardized, provider-agnostic components."
    )
    return {
        "messages": [AIMessage(content=reply)],
        "pillar_used": "LangChain",
    }


def langgraph_node(state: EcosystemState) -> dict[str, Any]:
    """Respond with guidance on LangGraph orchestration (Pillar 2)."""
    reply = (
        "[LangGraph] Use StateGraph, reducers, conditional edges, and checkpointers "
        "like InMemorySaver for cyclic, durable, stateful execution."
    )
    return {
        "messages": [AIMessage(content=reply)],
        "pillar_used": "LangGraph",
    }


def langsmith_node(state: EcosystemState) -> dict[str, Any]:
    """Respond with guidance on LangSmith observability (Pillar 3)."""
    tracing_enabled = os.getenv("LANGSMITH_TRACING", "false").lower() == "true"
    status = "ENABLED" if tracing_enabled else "OFF (set LANGSMITH_TRACING=true to enable)"
    reply = (
        f"[LangSmith] Observability captures traces, latency, cost, and evaluation "
        f"datasets automatically. Current tracing status: {status}."
    )
    return {
        "messages": [AIMessage(content=reply)],
        "pillar_used": "LangSmith",
    }


def build_ecosystem_graph() -> Any:
    """Assemble and compile the ecosystem router with in-memory persistence.

    Returns:
        A compiled LangGraph runnable backed by ``InMemorySaver``.
    """
    builder = StateGraph(EcosystemState)

    builder.add_node("classify_intent", classify_intent)
    builder.add_node("langchain_node", langchain_node)
    builder.add_node("langgraph_node", langgraph_node)
    builder.add_node("langsmith_node", langsmith_node)

    builder.add_edge(START, "classify_intent")
    builder.add_conditional_edges(
        "classify_intent",
        route_by_intent,
        path_map={
            "langchain_node": "langchain_node",
            "langgraph_node": "langgraph_node",
            "langsmith_node": "langsmith_node",
        },
    )
    builder.add_edge("langchain_node", END)
    builder.add_edge("langgraph_node", END)
    builder.add_edge("langsmith_node", END)

    # Pillar 2: thread-scoped short-term checkpoint persistence.
    checkpointer = InMemorySaver()
    return builder.compile(checkpointer=checkpointer)


def main() -> int:
    """Run three sample turns against a single thread to show state persistence."""
    sample_queries = [
        "How do I swap LLM providers with standardized messages?",
        "How do I add checkpoint memory and a retry loop?",
        "How do I trace latency and run evals on my agent?",
    ]

    try:
        app = build_ecosystem_graph()
        config: RunnableConfig = {"configurable": {"thread_id": "ecosystem-demo-1"}}

        print("=== Offline Ecosystem Workflow (LangChain + LangGraph + LangSmith) ===")
        for idx, query in enumerate(sample_queries, start=1):
            result = app.invoke(
                {
                    "messages": [HumanMessage(content=query)],
                    "intent": "",
                    "pillar_used": "",
                },
                config=config,
            )
            latest_ai = result["messages"][-1].content
            print(f"\nTurn {idx} | Intent: {result['intent']} | Pillar: {result['pillar_used']}")
            print(f"  User: {query}")
            print(f"  Bot : {latest_ai}")

        # Verify that MessagesState's add_messages reducer accumulated all 6 messages.
        snapshot = app.get_state(config)
        total_messages = len(snapshot.values.get("messages", []))
        print(f"\nPersisted messages on thread 'ecosystem-demo-1': {total_messages}")
        return 0
    except Exception as exc:  # pragma: no cover - defensive CLI error handling
        print(f"Error running ecosystem workflow: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
