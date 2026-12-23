"""Long-term (cross-thread) memory example using InMemoryStore and Runtime[Context].

Demonstrates:
- Defining a typed ``context_schema`` dataclass (LangGraph >= 1.0.0 pattern).
- Compiling a graph with both ``InMemorySaver`` and ``InMemoryStore``.
- Reading and writing cross-thread user preferences via ``runtime.store``.
- Verifying that long-term facts written in thread 1 are recalled in thread 2,
  while remaining isolated from other users.

Runs completely offline with zero API keys or network calls.
Requires: ``langgraph>=1.0.0``, ``langchain-core>=1.0.0``.

Run:
    python 08-memory-and-persistence/02-long-term-memory/code/01_long_term_memory.py
"""

from __future__ import annotations

from dataclasses import dataclass

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore


@dataclass(frozen=True)
class UserContext:
    """Static run-scoped runtime context passed via ``context=...``."""

    user_id: str


def memory_assistant(
    state: MessagesState,
    runtime: Runtime[UserContext],
) -> dict[str, list[AIMessage]]:
    """Persist and recall user preferences across threads via ``runtime.store``."""
    assert runtime.store is not None, "Graph must be compiled with a BaseStore."

    user_id = runtime.context.user_id
    namespace = ("users", user_id, "preferences")
    last_text = str(state["messages"][-1].content)
    lowered = last_text.lower()

    # Write path: extract a simple preference statement.
    if "prefer " in lowered:
        preference = last_text.split("prefer ", 1)[1].strip(" .!?")
        runtime.store.put(namespace, "communication", {"style": preference})
        return {
            "messages": [
                AIMessage(content=f"Saved preference for {user_id}: {preference}.")
            ]
        }

    # Read path: retrieve the preference across any thread belonging to this user.
    item = runtime.store.get(namespace, "communication")
    if item is not None:
        style = item.value["style"]
        return {
            "messages": [
                AIMessage(content=f"Recalled preference for {user_id}: {style}.")
            ]
        }

    return {
        "messages": [
            AIMessage(content=f"No long-term preferences saved yet for {user_id}.")
        ]
    }


def build_graph():
    """Compile a graph wired with both short-term checkpointer and long-term store."""
    builder = StateGraph(MessagesState, context_schema=UserContext)
    builder.add_node("memory_assistant", memory_assistant)
    builder.add_edge(START, "memory_assistant")
    builder.add_edge("memory_assistant", END)

    checkpointer = InMemorySaver()
    store = InMemoryStore()
    return builder.compile(checkpointer=checkpointer, store=store), store


def main() -> None:
    """Demonstrate cross-thread persistence and per-user namespace isolation."""
    graph, store = build_graph()

    alice_ctx = UserContext(user_id="alice")
    bob_ctx = UserContext(user_id="bob")

    # Thread 1: Alice saves a long-term preference.
    cfg_thread_1: RunnableConfig = {"configurable": {"thread_id": "alice-thread-1"}}
    res_1 = graph.invoke(
        {"messages": [HumanMessage(content="I prefer concise bullet summaries.")]},
        config=cfg_thread_1,
        context=alice_ctx,
    )
    print("Alice thread 1:", res_1["messages"][-1].content)
    assert "concise bullet summaries" in str(res_1["messages"][-1].content)

    # Thread 2: brand-new thread_id, empty short-term history, yet Alice's preference persists!
    cfg_thread_2: RunnableConfig = {"configurable": {"thread_id": "alice-thread-2"}}
    res_2 = graph.invoke(
        {"messages": [HumanMessage(content="What style should you use?")]},
        config=cfg_thread_2,
        context=alice_ctx,
    )
    print("Alice thread 2:", res_2["messages"][-1].content)
    assert "concise bullet summaries" in str(res_2["messages"][-1].content)
    assert len(res_2["messages"]) == 2  # Short-term history is fresh in thread 2.

    # Different user namespace must not see Alice's preference.
    cfg_bob: RunnableConfig = {"configurable": {"thread_id": "bob-thread-1"}}
    res_bob = graph.invoke(
        {"messages": [HumanMessage(content="What style should you use?")]},
        config=cfg_bob,
        context=bob_ctx,
    )
    print("Bob thread 1:  ", res_bob["messages"][-1].content)
    assert "No long-term preferences" in str(res_bob["messages"][-1].content)

    # Direct inspection via store API.
    stored = store.get(("users", "alice", "preferences"), "communication")
    assert stored is not None
    assert stored.value == {"style": "concise bullet summaries"}

    print("Long-term memory assertions passed.")


if __name__ == "__main__":
    main()
