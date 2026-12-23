"""Using the built-in MessagesState schema (offline simulated reply).

`MessagesState` is a prebuilt `TypedDict` providing:
    messages: Annotated[list[AnyMessage], add_messages]

Subclass it to attach domain-specific fields (such as `turn_count`,
`user_id`, or `summary`) while inheriting ID-aware message reduction.
"""

from __future__ import annotations

from typing import Any

from langchain_core.messages import AIMessage, HumanMessage

from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph


class ChatState(MessagesState):
    """Conversation state extending MessagesState with a turn counter."""

    turn_count: int


def simulated_bot(state: ChatState) -> dict[str, Any]:
    """Echo the latest user message without requiring an external LLM API key."""
    last_user_msg = state["messages"][-1].content
    reply = AIMessage(content=f"Echo from LangGraph: {last_user_msg}")
    # Return only the new message list; `add_messages` appends it to history.
    return {"messages": [reply], "turn_count": state.get("turn_count", 0) + 1}


def build_graph() -> CompiledStateGraph[Any, Any, Any, Any]:
    """Construct and compile the single-node chat graph."""
    builder = StateGraph(ChatState)
    builder.add_node("bot", simulated_bot)
    builder.add_edge(START, "bot")
    builder.add_edge("bot", END)
    return builder.compile()


if __name__ == "__main__":
    app = build_graph()
    result = app.invoke({"messages": [HumanMessage(content="Hello!")], "turn_count": 0})
    for msg in result["messages"]:
        print(f"{msg.type}: {msg.content}")
    print("turn_count:", result["turn_count"])
