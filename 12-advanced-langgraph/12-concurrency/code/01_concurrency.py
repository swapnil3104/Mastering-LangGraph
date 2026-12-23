"""Offline demonstration of concurrency control in LangGraph (>=1.0.0).

Covers:
1. Dynamic Send fan-out throttled by config={"max_concurrency": 2}, proving
   peak simultaneous active workers is bounded cleanly (== 2, never > 2).
2. Race-free barrier aggregation using operator.add.
3. Overlapping independent runs via asyncio.gather with isolated thread_ids.

Requires langgraph>=1.0.0. No API keys or network access required.
"""

from __future__ import annotations

import asyncio
import operator
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send


class BatchState(TypedDict):
    """State for throttled Send map-reduce fan-out."""

    items: list[str]
    results: Annotated[list[str], operator.add]


class WorkerPayload(TypedDict):
    """Compact per-worker input payload."""

    item: str


async def run_throttled_fanout_demo() -> None:
    """Verify max_concurrency=2 caps in-flight Send workers across 6 items."""
    active = 0
    peak_active = 0

    def fan_out(state: BatchState) -> list[Send]:
        return [Send("worker", {"item": item}) for item in state["items"]]

    async def worker(payload: WorkerPayload) -> dict[str, list[str]]:
        nonlocal active, peak_active
        active += 1
        if active > peak_active:
            peak_active = active
        try:
            await asyncio.sleep(0.03)
            return {"results": [f"done:{payload['item']}"]}
        finally:
            active -= 1

    def aggregate(state: BatchState) -> dict[str, object]:
        assert len(state["results"]) == 6
        return {}

    builder = StateGraph(BatchState)
    builder.add_node("worker", worker)
    builder.add_node("aggregate", aggregate)
    builder.add_conditional_edges(START, fan_out, ["worker"])
    builder.add_edge("worker", "aggregate")
    builder.add_edge("aggregate", END)
    graph = builder.compile()

    items = [f"item-{i}" for i in range(6)]
    res = await graph.ainvoke(
        {"items": items, "results": []},
        config={"max_concurrency": 2},
    )

    print(f"Processed: {len(res['results'])} items | peak_active={peak_active} (limit=2)")
    assert sorted(res["results"]) == sorted(f"done:{i}" for i in items)
    assert peak_active <= 2, f"Expected peak_active <= 2, got {peak_active}"
    assert peak_active == 2, f"Expected actual concurrency == 2, got {peak_active}"


class SessionState(TypedDict):
    """Per-thread isolated state for concurrent overlapping runs."""

    tag: str
    output: str


async def session_node(state: SessionState) -> dict[str, str]:
    await asyncio.sleep(0.02)
    return {"output": f"{state['tag']}:ok"}


async def run_isolated_threads_demo() -> None:
    """Verify multiple concurrent runs share one compiled graph cleanly."""
    builder = StateGraph(SessionState)
    builder.add_node("work", session_node)
    builder.add_edge(START, "work")
    builder.add_edge("work", END)
    graph = builder.compile(checkpointer=InMemorySaver())

    tags = ["t-1", "t-2", "t-3"]
    results = await asyncio.gather(
        *(
            graph.ainvoke(
                {"tag": tag, "output": ""},
                config={"configurable": {"thread_id": tag}},
            )
            for tag in tags
        )
    )

    outputs = [r["output"] for r in results]
    print(f"Thread outputs: {outputs}")
    assert outputs == ["t-1:ok", "t-2:ok", "t-3:ok"]


async def run_all() -> None:
    print("=== 1. Throttled Send Fan-Out (6 items, max_concurrency=2) ===")
    await run_throttled_fanout_demo()

    print("\n=== 2. Concurrent Independent Threads (asyncio.gather) ===")
    await run_isolated_threads_demo()

    print("All concurrency assertions passed.")


def main() -> None:
    asyncio.run(run_all())


if __name__ == "__main__":
    main()
