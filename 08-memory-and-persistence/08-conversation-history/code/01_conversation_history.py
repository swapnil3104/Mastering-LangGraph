"""Conversation history management: trimming, summarization, and message deletion.

Demonstrates:
- Extending ``MessagesState`` with a ``summary`` field.
- Using ``trim_messages`` with a deterministic offline token estimator to bound
  the context window passed to an LLM without losing system instructions.
- Summarizing older turns and deleting them from persisted state via ``RemoveMessage``.
- Resetting a conversation cleanly using ``REMOVE_ALL_MESSAGES``.

Runs completely offline with zero API keys or network calls.
Requires: ``langgraph>=1.0.0``, ``langchain-core>=1.0.0``.

Run:
    python 08-memory-and-persistence/08-conversation-history/code/01_conversation_history.py
"""

from __future__ import annotations

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    RemoveMessage,
    SystemMessage,
    trim_messages,
)
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.message import REMOVE_ALL_MESSAGES


class ChatState(MessagesState):
    """Conversation state carrying both recent messages and a rolling summary."""

    summary: str


MAX_MESSAGES_BEFORE_SUMMARIZE = 6
KEEP_RECENT_MESSAGES = 2


def estimate_tokens(messages: list[BaseMessage]) -> int:
    """Offline word-based token estimator for ``trim_messages``."""
    return sum(max(1, len(str(m.content).split())) for m in messages)


def respond_node(state: ChatState) -> dict[str, list[AIMessage]]:
    """Build a bounded prompt using ``trim_messages`` and emit a reply."""
    prompt_messages: list[BaseMessage] = []
    if state.get("summary"):
        prompt_messages.append(
            SystemMessage(content=f"Conversation summary so far: {state['summary']}")
        )
    else:
        prompt_messages.append(SystemMessage(content="You are a concise study assistant."))
    prompt_messages.extend(state["messages"])

    trimmed = trim_messages(
        prompt_messages,
        max_tokens=40,
        strategy="last",
        token_counter=estimate_tokens,
        include_system=True,
        allow_partial=False,
        start_on="human",
    )
    last_human = next(
        (m for m in reversed(trimmed) if isinstance(m, HumanMessage)),
        HumanMessage(content=""),
    )
    reply = f"[ctx={len(trimmed)} msgs] Noted: {last_human.content}"
    return {"messages": [AIMessage(content=reply)]}


def should_summarize(state: ChatState) -> str:
    """Trigger compaction once raw history exceeds the configured threshold."""
    if len(state["messages"]) > MAX_MESSAGES_BEFORE_SUMMARIZE:
        return "summarize"
    return END


def summarize_and_prune(state: ChatState) -> dict[str, object]:
    """Fold older messages into ``summary`` and remove them via ``RemoveMessage``."""
    to_compact = state["messages"][:-KEEP_RECENT_MESSAGES]
    snippets = [f"{m.type}: {m.content}" for m in to_compact]
    prior = state.get("summary", "")
    new_summary = " | ".join(part for part in [prior, "; ".join(snippets)] if part)

    deletions = [
        RemoveMessage(id=m.id) for m in to_compact if m.id is not None
    ]
    return {"summary": new_summary, "messages": deletions}


def build_graph():
    """Compile the conversation-history-aware graph with ``InMemorySaver``."""
    builder = StateGraph(ChatState)
    builder.add_node("respond", respond_node)
    builder.add_node("summarize", summarize_and_prune)
    builder.add_edge(START, "respond")
    builder.add_conditional_edges("respond", should_summarize, ["summarize", END])
    builder.add_edge("summarize", END)
    return builder.compile(checkpointer=InMemorySaver())


def main() -> None:
    """Simulate a multi-turn chat triggering automatic summarization and full reset."""
    graph = build_graph()
    config: RunnableConfig = {"configurable": {"thread_id": "study-session-7"}}

    turns = [
        "Explain checkpointers briefly.",
        "What is a thread_id?",
        "How does InMemoryStore differ from InMemorySaver?",
        "When should I summarize conversation history?",
    ]
    for idx, text in enumerate(turns, start=1):
        out = graph.invoke(
            {"messages": [HumanMessage(content=text)]},
            config=config,
        )
        print(
            f"After turn {idx}: kept={len(out['messages'])} msgs, "
            f"summary_len={len(out.get('summary', ''))}"
        )

    final_state = graph.get_state(config)
    assert len(final_state.values["messages"]) == KEEP_RECENT_MESSAGES
    assert "Explain checkpointers briefly." in final_state.values["summary"]
    assert "What is a thread_id?" in final_state.values["summary"]

    # Demonstrate full conversation reset using REMOVE_ALL_MESSAGES.
    graph.update_state(
        config,
        {"messages": [RemoveMessage(id=REMOVE_ALL_MESSAGES)], "summary": ""},
    )
    reset_state = graph.get_state(config)
    assert reset_state.values["messages"] == []
    assert reset_state.values["summary"] == ""

    print("Conversation history assertions passed.")


if __name__ == "__main__":
    main()
