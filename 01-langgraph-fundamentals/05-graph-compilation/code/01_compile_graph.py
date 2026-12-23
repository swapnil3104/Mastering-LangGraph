"""Compile a StateGraph with and without a checkpointer and inspect metadata.

Demonstrates reusing a single uncompiled `StateGraph` builder factory to
compile both a stateless graph and a thread-isolated stateful graph backed
by `InMemorySaver`.
"""

from __future__ import annotations

from typing import TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph


class CounterState(TypedDict):
    """Minimal numeric state incremented on each invocation."""

    count: int


def increment(state: CounterState) -> dict[str, int]:
    """Return a partial update advancing `count` by 1."""
    return {"count": state["count"] + 1}


def build_builder() -> StateGraph:
    """Return an uncompiled StateGraph so callers can choose compile options."""
    builder = StateGraph(CounterState)
    builder.add_node("increment", increment)
    builder.add_edge(START, "increment")
    builder.add_edge("increment", END)
    return builder


def main() -> None:
    """Compile stateless and checkpointed variants from the same builder."""
    builder = build_builder()

    # 1. Stateless compiled graph: snapshots are discarded after invoke().
    stateless_app = builder.compile(name="stateless_counter")
    print("Stateless invoke:", stateless_app.invoke({"count": 0}))

    # 2. Checkpointed compiled graph: InMemorySaver stores state per thread_id.
    memory = InMemorySaver()
    stateful_app = builder.compile(checkpointer=memory, name="stateful_counter")
    config: RunnableConfig = {
        "configurable": {"thread_id": "demo-thread"},
        "recursion_limit": 10,  # Explicit override (LangGraph default is 25).
    }
    print("Stateful invoke:", stateful_app.invoke({"count": 10}, config=config))

    # Inspect the persisted checkpoint snapshot for this thread_id.
    snapshot = stateful_app.get_state(config)
    print("Saved snapshot:", snapshot.values)


if __name__ == "__main__":
    main()
