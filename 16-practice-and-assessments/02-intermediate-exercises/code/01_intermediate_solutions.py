"""Reference solutions for Module 16 / 02 — Intermediate Exercises.

Demonstrates custom reducers, dynamic Send map-reduce, Command routing,
and thread-isolated InMemorySaver checkpointing (all offline, langgraph >= 1.0.0).
"""

from __future__ import annotations

import operator
import uuid
from typing import Annotated, Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, Send


# ---------------------------------------------------------------------------
# Drill 1: Parallel Fan-Out / Fan-In with Custom Deduplicating Reducer
# ---------------------------------------------------------------------------
def merge_unique(left: list[str], right: list[str]) -> list[str]:
    """Pure reducer combining lists while preserving first-seen order."""
    return list(dict.fromkeys([*left, *right]))


class TagState(TypedDict):
    text: str
    tags: Annotated[list[str], merge_unique]
    summary: str


def extract_keywords(state: TagState) -> dict:
    return {"tags": ["python", "langgraph", "agents"]}


def extract_topics(state: TagState) -> dict:
    # Intentionally overlaps on "langgraph" to prove deduplication works.
    return {"tags": ["langgraph", "async"]}


def summarize_tags(state: TagState) -> dict:
    return {"summary": f"Found {len(state['tags'])} unique tags: {', '.join(state['tags'])}"}


def build_tag_diamond():
    builder = StateGraph(TagState)
    builder.add_node("extract_keywords", extract_keywords)
    builder.add_node("extract_topics", extract_topics)
    builder.add_node("summarize", summarize_tags)

    builder.add_edge(START, "extract_keywords")
    builder.add_edge(START, "extract_topics")
    # List source forms a fan-in join waiting for both parallel branches.
    builder.add_edge(["extract_keywords", "extract_topics"], "summarize")
    builder.add_edge("summarize", END)
    return builder.compile()


# ---------------------------------------------------------------------------
# Drill 2: Dynamic Map-Reduce with Send
# ---------------------------------------------------------------------------
class MapReduceState(TypedDict):
    numbers: list[int]
    squares: Annotated[list[int], operator.add]
    total: int


class WorkerPayload(TypedDict):
    number: int


def dispatch_workers(state: MapReduceState) -> list[Send] | Literal["reduce_sum"]:
    """Spawn one parallel worker per number, or jump straight to reduce if empty."""
    if not state["numbers"]:
        return "reduce_sum"
    return [Send("square_worker", {"number": n}) for n in state["numbers"]]


def square_worker(payload: WorkerPayload) -> dict:
    n = payload["number"]
    return {"squares": [n * n]}


def reduce_sum(state: MapReduceState) -> dict:
    return {"total": sum(state["squares"])}


def build_map_reduce():
    builder = StateGraph(MapReduceState)
    builder.add_node("square_worker", square_worker)
    builder.add_node("reduce_sum", reduce_sum)

    builder.add_conditional_edges(START, dispatch_workers, ["square_worker", "reduce_sum"])
    builder.add_edge("square_worker", "reduce_sum")
    builder.add_edge("reduce_sum", END)
    return builder.compile()


# ---------------------------------------------------------------------------
# Drill 3: Thread-Scoped Persistence & Command Routing
# ---------------------------------------------------------------------------
class TicketState(TypedDict):
    notes: Annotated[list[str], operator.add]
    priority: str
    handler: str


def triage(state: TicketState) -> Command[Literal["urgent_handler", "normal_handler"]]:
    """Update priority and jump dynamically in a single node using Command."""
    latest = state["notes"][-1].lower() if state["notes"] else ""
    if "outage" in latest or "urgent" in latest:
        return Command(update={"priority": "high"}, goto="urgent_handler")
    return Command(update={"priority": "normal"}, goto="normal_handler")


def urgent_handler(state: TicketState) -> dict:
    return {"handler": "on-call-sre"}


def normal_handler(state: TicketState) -> dict:
    return {"handler": "support-queue"}


def build_ticket_graph():
    builder = StateGraph(TicketState)
    builder.add_node("triage", triage)
    builder.add_node("urgent_handler", urgent_handler)
    builder.add_node("normal_handler", normal_handler)
    builder.add_edge(START, "triage")
    builder.add_edge("urgent_handler", END)
    builder.add_edge("normal_handler", END)
    return builder.compile(checkpointer=InMemorySaver())


def main() -> None:
    tag_app = build_tag_diamond()
    res1 = tag_app.invoke({"text": "LangGraph async agents", "tags": [], "summary": ""})
    assert res1["tags"] == ["python", "langgraph", "agents", "async"]
    print("[Drill 1] Unique tags:", res1["tags"])

    mr_app = build_map_reduce()
    res2 = mr_app.invoke({"numbers": [1, 2, 3, 4], "squares": [], "total": 0})
    assert sorted(res2["squares"]) == [1, 4, 9, 16]
    assert res2["total"] == 30
    empty_res = mr_app.invoke({"numbers": [], "squares": [], "total": 0})
    assert empty_res["total"] == 0
    print("[Drill 2] Squares map-reduce:", sorted(res2["squares"]), "| sum=", res2["total"])

    ticket_app = build_ticket_graph()
    alice_cfg = {"configurable": {"thread_id": f"alice-{uuid.uuid4().hex}"}}
    bob_cfg = {"configurable": {"thread_id": f"bob-{uuid.uuid4().hex}"}}

    ticket_app.invoke({"notes": ["hi"]}, config=alice_cfg)
    alice_final = ticket_app.invoke({"notes": ["follow-up outage"]}, config=alice_cfg)
    bob_final = ticket_app.invoke({"notes": ["other"]}, config=bob_cfg)

    assert alice_final["notes"] == ["hi", "follow-up outage"]
    assert alice_final["handler"] == "on-call-sre"
    assert bob_final["notes"] == ["other"]
    assert bob_final["handler"] == "support-queue"
    history = list(ticket_app.get_state_history(alice_cfg))
    assert len(history) >= 2
    print(f"[Drill 3] Alice={alice_final['notes']}, Bob={bob_final['notes']}, Alice checkpoints={len(history)}")

    print("All intermediate drills passed!")


if __name__ == "__main__":
    main()
