"""Thread management example: isolation, inspection, listing, and deletion.

Demonstrates:
- Creating and tracking multiple independent ``thread_id`` sessions.
- Namespacing thread IDs cleanly (e.g., ``tenant:user:session``).
- Inspecting per-thread state with ``get_state`` and ``get_state_history``.
- Deleting a thread's checkpoints with ``checkpointer.delete_thread(thread_id)``.
- Verifying that deleting one thread leaves all other threads intact.

Runs completely offline with zero API keys or network calls.
Requires: ``langgraph>=1.0.0``.

Run:
    python 08-memory-and-persistence/04-thread-management/code/01_thread_management.py
"""

from __future__ import annotations

from dataclasses import dataclass, field
import operator
from typing import Annotated, TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph


class TicketState(TypedDict):
    """Support-ticket conversation state tracked per thread."""

    ticket_id: str
    events: Annotated[list[str], operator.add]


def log_event(state: TicketState) -> dict[str, list[str]]:
    """Record a deterministic processing acknowledgement."""
    return {"events": [f"ack:{state['ticket_id']}:{len(state['events'])}"]}


@dataclass
class ThreadRegistry:
    """Lightweight metadata index mapping users to their active thread IDs."""

    by_user: dict[str, list[str]] = field(default_factory=dict)

    def register(self, user_id: str, thread_id: str) -> None:
        threads = self.by_user.setdefault(user_id, [])
        if thread_id not in threads:
            threads.append(thread_id)

    def list_for_user(self, user_id: str) -> list[str]:
        return list(self.by_user.get(user_id, []))

    def remove(self, user_id: str, thread_id: str) -> None:
        if user_id in self.by_user:
            self.by_user[user_id] = [t for t in self.by_user[user_id] if t != thread_id]


def make_thread_id(tenant: str, user_id: str, session: str) -> str:
    """Build a collision-free hierarchical thread identifier."""
    return f"{tenant}:{user_id}:{session}"


def main() -> None:
    """Create, isolate, inspect, and prune multiple threads."""
    builder = StateGraph(TicketState)
    builder.add_node("log_event", log_event)
    builder.add_edge(START, "log_event")
    builder.add_edge("log_event", END)

    checkpointer = InMemorySaver()
    graph = builder.compile(checkpointer=checkpointer)
    registry = ThreadRegistry()

    t1 = make_thread_id("acme", "alice", "billing-101")
    t2 = make_thread_id("acme", "alice", "shipping-202")
    t3 = make_thread_id("acme", "bob", "refund-303")

    for user, tid, payload in [
        ("alice", t1, "invoice-requested"),
        ("alice", t1, "invoice-sent"),
        ("alice", t2, "label-created"),
        ("bob", t3, "refund-opened"),
    ]:
        registry.register(user, tid)
        cfg: RunnableConfig = {"configurable": {"thread_id": tid}}
        graph.invoke({"ticket_id": tid, "events": [payload]}, config=cfg)

    assert registry.list_for_user("alice") == [t1, t2]
    assert registry.list_for_user("bob") == [t3]

    # Verify independent state counts.
    t1_state = graph.get_state({"configurable": {"thread_id": t1}})
    t2_state = graph.get_state({"configurable": {"thread_id": t2}})
    print("Alice billing events:", t1_state.values["events"])
    print("Alice shipping events:", t2_state.values["events"])
    assert len(t1_state.values["events"]) == 4  # 2 inputs + 2 acks
    assert len(t2_state.values["events"]) == 2  # 1 input + 1 ack

    # GDPR / retention cleanup: delete Alice's billing thread only.
    checkpointer.delete_thread(t1)
    registry.remove("alice", t1)

    deleted_state = graph.get_state({"configurable": {"thread_id": t1}})
    assert deleted_state.values == {}
    assert list(graph.get_state_history({"configurable": {"thread_id": t1}})) == []

    # Sibling and other-user threads remain unaffected.
    assert len(graph.get_state({"configurable": {"thread_id": t2}}).values["events"]) == 2
    assert len(graph.get_state({"configurable": {"thread_id": t3}}).values["events"]) == 2
    assert registry.list_for_user("alice") == [t2]

    print("Thread management assertions passed.")


if __name__ == "__main__":
    main()
