"""Runnable offline Parallel Agents example (langgraph >= 1.0.0).

Demonstrates dynamic Send() map-reduce in LangGraph with zero API keys:
    START -> planner --(Send x N)--> worker (isolated WorkerInput)
                     --(if empty)--> synthesizer
    worker -> synthesizer -> END

Key concepts illustrated:
    1. Dynamic runtime fan-out via langgraph.types.Send.
    2. Pure, deterministic, deduplicating merge_by_task_id reducer.
    3. Partial failure tolerance (1 failed item does not crash siblings).
    4. Empty-batch short-circuit routing directly to synthesizer.
"""

from __future__ import annotations

from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send


class TaskResult(TypedDict):
    """Structured outcome returned by each parallel worker invocation."""

    task_id: int
    task_text: str
    status: Literal["ok", "error"]
    output: str


def merge_by_task_id(
    existing: list[TaskResult],
    incoming: list[TaskResult],
) -> list[TaskResult]:
    """Pure, order-preserving deterministic reducer keyed and sorted by task_id."""
    by_id: dict[int, TaskResult] = {item["task_id"]: item for item in existing}
    for item in incoming:
        by_id[item["task_id"]] = item
    return [by_id[k] for k in sorted(by_id)]


class WorkerInput(TypedDict):
    """Minimal isolated payload delivered to a single Send() worker."""

    task_id: int
    task_text: str


class MapReduceState(TypedDict):
    """Parent graph state aggregating concurrent worker results."""

    tasks: list[str]
    results: Annotated[list[TaskResult], merge_by_task_id]
    summary: str


def planner_node(state: MapReduceState) -> dict[str, object]:
    """Validates or normalizes the task list before dynamic fan-out."""
    cleaned = [t.strip() for t in state["tasks"] if t.strip()]
    return {"tasks": cleaned}


def fan_out_workers(state: MapReduceState) -> list[Send] | Literal["synthesizer"]:
    """Spawn one isolated worker per task, or skip cleanly when empty."""
    if not state["tasks"]:
        return "synthesizer"
    return [
        Send("worker", {"task_id": idx, "task_text": text})
        for idx, text in enumerate(state["tasks"])
    ]


def worker_node(state: WorkerInput) -> dict[str, list[TaskResult]]:
    """Process one isolated task; errors become structured data, not crashes."""
    task_id = state["task_id"]
    text = state["task_text"]

    if "timeout" in text.lower():
        result: TaskResult = {
            "task_id": task_id,
            "task_text": text,
            "status": "error",
            "output": f"Simulated timeout on '{text}'",
        }
    elif "latency" in text.lower():
        result = {
            "task_id": task_id,
            "task_text": text,
            "status": "ok",
            "output": "latency: P95 reduced by 38% via caching",
        }
    elif "security" in text.lower():
        result = {
            "task_id": task_id,
            "task_text": text,
            "status": "ok",
            "output": "security: zero critical findings in auth diff",
        }
    else:
        result = {
            "task_id": task_id,
            "task_text": text,
            "status": "ok",
            "output": "cost: estimated savings $1,200/month",
        }

    return {"results": [result]}


def synthesizer_node(state: MapReduceState) -> dict[str, str]:
    """Aggregate sorted worker outcomes into a final report."""
    total = len(state["results"])
    ok_count = sum(1 for r in state["results"] if r["status"] == "ok")
    err_count = total - ok_count

    if total == 0:
        return {"summary": "0/0 succeeded (no tasks dispatched)."}

    lines = [f"{ok_count}/{total} succeeded, {err_count} failed."]
    for r in state["results"]:
        lines.append(f"- [{r['task_id']}] {r['status']:5s} | {r['output']}")
    return {"summary": "\n".join(lines)}


def build_parallel_graph():
    builder = StateGraph(MapReduceState)
    builder.add_node("planner", planner_node)
    builder.add_node("worker", worker_node)
    builder.add_node("synthesizer", synthesizer_node)

    builder.add_edge(START, "planner")
    builder.add_conditional_edges(
        "planner",
        fan_out_workers,
        ["worker", "synthesizer"],
    )
    builder.add_edge("worker", "synthesizer")
    builder.add_edge("synthesizer", END)
    return builder.compile()


def main() -> None:
    """Validate Send() map-reduce, deterministic sorting, partial errors, and empty input."""
    # Standalone reducer test: reversed arrival order still sorts deterministically.
    r2: TaskResult = {"task_id": 2, "task_text": "c", "status": "ok", "output": "two"}
    r0: TaskResult = {"task_id": 0, "task_text": "a", "status": "ok", "output": "zero"}
    assert [r["task_id"] for r in merge_by_task_id([r2], [r0])] == [0, 2]

    graph = build_parallel_graph()

    res = graph.invoke(
        {
            "tasks": [
                "latency audit",
                "security scan",
                "timeout external_benchmark",
                "cost estimate",
            ],
            "results": [],
            "summary": "",
        },
        config={"max_concurrency": 4},
    )
    assert [r["task_id"] for r in res["results"]] == [0, 1, 2, 3]
    assert sum(1 for r in res["results"] if r["status"] == "ok") == 3
    assert sum(1 for r in res["results"] if r["status"] == "error") == 1
    assert "3/4 succeeded, 1 failed." in res["summary"]

    empty = graph.invoke({"tasks": [], "results": [], "summary": ""})
    assert empty["results"] == []
    assert "0/0 succeeded" in empty["summary"]

    print("=== Parallel Agents (Send Map-Reduce) Demo (Offline) ===")
    print("Tasks dispatched:", len(res["tasks"]))
    print(res["summary"])
    print("\nEmpty-list run:", empty["summary"])
    print("\nAll assertions passed.")


if __name__ == "__main__":
    main()
