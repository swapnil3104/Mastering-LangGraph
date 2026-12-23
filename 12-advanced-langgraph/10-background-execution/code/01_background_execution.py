"""Offline demonstration of background execution patterns in LangGraph (>=1.0.0).

Covers:
1. Non-blocking async job submission returning lightweight job handles immediately.
2. Per-job thread_id isolation with live progress updates via astream(stream_mode="updates").
3. Backpressure limiting concurrent runs via asyncio.Semaphore.
4. Cooperative cancellation preserving completed checkpoints and re-raising CancelledError.

Requires langgraph>=1.0.0. No API keys or network access required.
"""

from __future__ import annotations

import asyncio
import operator
from dataclasses import dataclass, field
from typing import Annotated, Any, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph


class JobState(TypedDict):
    """State tracking multi-step async job execution."""

    job_id: str
    delay_s: float
    steps: Annotated[list[str], operator.add]


async def step_1(state: JobState) -> dict[str, list[str]]:
    await asyncio.sleep(state["delay_s"])
    return {"steps": ["step_1"]}


async def step_2(state: JobState) -> dict[str, list[str]]:
    await asyncio.sleep(state["delay_s"])
    return {"steps": ["step_2"]}


async def step_3(state: JobState) -> dict[str, list[str]]:
    await asyncio.sleep(state["delay_s"])
    return {"steps": ["step_3"]}


def build_job_graph():
    """Compile async multi-step workflow backed by InMemorySaver."""
    builder = StateGraph(JobState)
    builder.add_node("step_1", step_1)
    builder.add_node("step_2", step_2)
    builder.add_node("step_3", step_3)
    builder.add_edge(START, "step_1")
    builder.add_edge("step_1", "step_2")
    builder.add_edge("step_2", "step_3")
    builder.add_edge("step_3", END)
    return builder.compile(checkpointer=InMemorySaver())


@dataclass
class JobRecord:
    """In-memory status entry (use Postgres/Redis in multi-process production)."""

    job_id: str
    status: str = "queued"
    progress: list[str] = field(default_factory=list)
    result: dict[str, Any] | None = None
    error: str | None = None


class BackgroundJobManager:
    """Lightweight async runner holding strong references to active tasks."""

    def __init__(self, graph: Any, max_concurrent: int = 2) -> None:
        self._graph = graph
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self.records: dict[str, JobRecord] = {}
        self._tasks: dict[str, asyncio.Task[None]] = {}

    def submit(self, job_id: str, delay_s: float) -> JobRecord:
        """Schedule a job non-blockingly with its own isolated thread_id."""
        record = JobRecord(job_id=job_id)
        self.records[job_id] = record
        task = asyncio.create_task(self._execute(record, delay_s))
        self._tasks[job_id] = task  # Keep strong reference until completion.
        return record

    async def _execute(self, record: JobRecord, delay_s: float) -> None:
        config = {"configurable": {"thread_id": record.job_id}}
        payload: JobState = {"job_id": record.job_id, "delay_s": delay_s, "steps": []}
        try:
            async with self._semaphore:
                record.status = "running"
                async for update in self._graph.astream(
                    payload, config=config, stream_mode="updates", durability="sync"
                ):
                    record.progress.extend(update.keys())
                snapshot = await self._graph.aget_state(config)
                record.result = dict(snapshot.values)
                record.status = "completed"
        except asyncio.CancelledError:
            record.status = "cancelled"
            raise
        except Exception as exc:
            record.status = "failed"
            record.error = str(exc)
        finally:
            self._tasks.pop(record.job_id, None)

    async def cancel(self, job_id: str) -> None:
        """Cooperatively cancel an in-flight background job."""
        task = self._tasks.get(job_id)
        if task is None:
            return
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

    async def wait_all(self) -> None:
        """Await all currently active background tasks."""
        if self._tasks:
            await asyncio.gather(*list(self._tasks.values()), return_exceptions=True)


async def run_demo() -> None:
    """Submit concurrent jobs, cancel one mid-flight, and verify isolation."""
    print("=== Background Execution Demo ===")
    graph = build_job_graph()
    manager = BackgroundJobManager(graph, max_concurrent=2)

    manager.submit("job-1", delay_s=0.02)
    manager.submit("job-2", delay_s=0.02)
    manager.submit("job-cancel", delay_s=0.25)
    print(f"Submitted jobs: {list(manager.records.keys())} (returned immediately!)")

    # Wait briefly, then cancel job-cancel before it completes all steps.
    await asyncio.sleep(0.05)
    await manager.cancel("job-cancel")
    await manager.wait_all()

    j1 = manager.records["job-1"]
    j2 = manager.records["job-2"]
    jc = manager.records["job-cancel"]

    print(f"Cancelled 'job-cancel' -> status={jc.status} | progress={jc.progress}")
    print(f"Completed 'job-1' -> status={j1.status} | steps={j1.result['steps'] if j1.result else None}")
    print(f"Completed 'job-2' -> status={j2.status} | steps={j2.result['steps'] if j2.result else None}")

    assert j1.status == "completed"
    assert j2.status == "completed"
    assert jc.status == "cancelled"
    assert j1.result is not None and j1.result["steps"] == ["step_1", "step_2", "step_3"]
    assert j2.result is not None and j2.result["steps"] == ["step_1", "step_2", "step_3"]
    assert j1.result["job_id"] == "job-1"
    assert j2.result["job_id"] == "job-2"
    assert len(jc.progress) < 3

    print("All background execution assertions passed.")


def main() -> None:
    """Entry point running the async background execution demo."""
    asyncio.run(run_demo())


if __name__ == "__main__":
    main()
