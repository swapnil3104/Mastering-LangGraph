"""Short-term (thread-scoped) memory example using LangGraph InMemorySaver.

Demonstrates:
- Defining a graph with ``MessagesState`` (which uses the ``add_messages`` reducer).
- Compiling with ``InMemorySaver`` to persist conversation state across turns.
- Continuing a multi-turn conversation via ``config={"configurable": {"thread_id": ...}}``.
- Proving isolation between two distinct ``thread_id`` values.

Runs completely offline with zero API keys or network calls.
Requires: ``langgraph>=1.0.0``, ``langchain-core>=1.0.0``.

Run:
    python 08-memory-and-persistence/01-short-term-memory/code/01_short_term_memory.py
"""

from __future__ import annotations

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph


def assistant_node(state: MessagesState) -> dict[str, list[AIMessage]]:
    """Deterministic offline assistant that remembers facts from prior turns."""
    messages = state["messages"]
    last_text = str(messages[-1].content)

    # Scan prior human messages in this thread for a simple "my name is <name>" fact.
    remembered_name: str | None = None
    for msg in messages:
        if isinstance(msg, HumanMessage):
            lowered = str(msg.content).lower()
            if "my name is " in lowered:
                remembered_name = str(msg.content).split("my name is ", 1)[1].strip(" .!?")

    if "what is my name" in last_text.lower():
        if remembered_name:
            reply = f"Your name is {remembered_name}."
        else:
            reply = "I do not know your name yet in this thread."
    elif remembered_name and "my name is " in last_text.lower():
        reply = f"Nice to meet you, {remembered_name}! I will remember that for this thread."
    else:
        reply = f"Turn {len(messages)} noted: {last_text}"

    return {"messages": [AIMessage(content=reply)]}


def build_graph():
    """Build and compile the short-term memory graph with InMemorySaver."""
    builder = StateGraph(MessagesState)
    builder.add_node("assistant", assistant_node)
    builder.add_edge(START, "assistant")
    builder.add_edge("assistant", END)

    # InMemorySaver stores checkpoints in RAM per thread_id.
    checkpointer = InMemorySaver()
    return builder.compile(checkpointer=checkpointer)


def main() -> None:
    """Run multi-turn thread continuity and isolation checks."""
    graph = build_graph()

    alice_config: RunnableConfig = {"configurable": {"thread_id": "thread-alice"}}
    bob_config: RunnableConfig = {"configurable": {"thread_id": "thread-bob"}}

    # Turn 1 on Alice's thread: share a fact.
    turn_1 = graph.invoke(
        {"messages": [HumanMessage(content="Hi, my name is Alice.")]},
        config=alice_config,
    )
    print("Alice turn 1:", turn_1["messages"][-1].content)

    # Turn 2 on Alice's thread: recall the fact from checkpointed thread state.
    turn_2 = graph.invoke(
        {"messages": [HumanMessage(content="What is my name?")]},
        config=alice_config,
    )
    print("Alice turn 2:", turn_2["messages"][-1].content)
    assert "Alice" in str(turn_2["messages"][-1].content)
    assert len(turn_2["messages"]) == 4  # 2 human + 2 AI messages accumulated

    # Bob's thread must NOT see Alice's short-term memory.
    bob_turn = graph.invoke(
        {"messages": [HumanMessage(content="What is my name?")]},
        config=bob_config,
    )
    print("Bob turn 1:  ", bob_turn["messages"][-1].content)
    assert "do not know" in str(bob_turn["messages"][-1].content).lower()
    assert len(bob_turn["messages"]) == 2  # 1 human + 1 AI message

    # Inspect the latest persisted snapshot for Alice's thread.
    snapshot = graph.get_state(alice_config)
    print("Alice persisted message count:", len(snapshot.values["messages"]))
    assert len(snapshot.values["messages"]) == 4
    assert snapshot.next == ()

    print("Short-term memory assertions passed.")


if __name__ == "__main__":
    main()
