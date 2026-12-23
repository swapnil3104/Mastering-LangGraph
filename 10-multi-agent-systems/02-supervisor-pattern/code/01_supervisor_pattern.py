"""Runnable offline Supervisor Pattern example (langgraph >= 1.0.0).

Implements a hub-and-spoke multi-agent team where one central supervisor
routes tasks to three specialist workers, tracks completion explicitly,
enforces a hard max_steps ceiling, and hands off to a dedicated synthesizer:

    START -> supervisor -> researcher -> supervisor
                        -> analyst    -> supervisor
                        -> writer     -> supervisor
                        -> synthesizer -> END

Zero API keys or network calls are required.
"""

from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

WorkerName = Literal["researcher", "analyst", "writer", "synthesizer"]


class WorkerResult(TypedDict):
    """Compact summary emitted by a worker back to the supervisor."""

    worker: str
    status: Literal["ok", "error"]
    summary: str


class SupervisorState(TypedDict):
    """State shared across the supervisor and hub-and-spoke workers."""

    request: str
    required_workers: list[str]
    completed_workers: Annotated[list[str], operator.add]
    active_task: str
    worker_results: Annotated[list[WorkerResult], operator.add]
    final_answer: str
    step_count: int
    max_steps: int
    route_log: Annotated[list[str], operator.add]


def supervisor_node(state: SupervisorState) -> Command[WorkerName]:
    """Central coordinator selecting the next worker or finalizing synthesis."""
    if state["step_count"] >= state["max_steps"]:
        return Command(
            update={"route_log": ["supervisor:max_steps->synthesizer"]},
            goto="synthesizer",
        )

    pending = [
        w for w in state["required_workers"] if w not in state["completed_workers"]
    ]
    if not pending:
        return Command(
            update={"route_log": ["supervisor:complete->synthesizer"]},
            goto="synthesizer",
        )

    next_worker = pending[0]
    # Narrow runtime value for static typing while keeping strict routing check.
    if next_worker not in ("researcher", "analyst", "writer"):
        return Command(
            update={"route_log": [f"supervisor:unknown({next_worker})->synthesizer"]},
            goto="synthesizer",
        )

    task_brief = f"[{next_worker}] Address slice for: {state['request']}"
    return Command(
        update={
            "active_task": task_brief,
            "step_count": state["step_count"] + 1,
            "route_log": [f"supervisor->{next_worker}"],
        },
        goto=next_worker,
    )


def researcher_node(state: SupervisorState) -> dict[str, object]:
    """Specialist gathering concise facts without leaking raw search noise."""
    result: WorkerResult = {
        "worker": "researcher",
        "status": "ok",
        "summary": "Identified 3 idle GPU clusters costing $18k/month.",
    }
    return {
        "completed_workers": ["researcher"],
        "worker_results": [result],
        "route_log": ["researcher:ok"],
    }


def analyst_node(state: SupervisorState) -> dict[str, object]:
    """Specialist computing quantitative projections from prior context."""
    monthly_savings = 18_000
    annual_savings = monthly_savings * 12
    result: WorkerResult = {
        "worker": "analyst",
        "status": "ok",
        "summary": f"Projected annual savings: ${annual_savings // 1000}k (32% compute reduction).",
    }
    return {
        "completed_workers": ["analyst"],
        "worker_results": [result],
        "route_log": ["analyst:ok"],
    }


def writer_node(state: SupervisorState) -> dict[str, object]:
    """Specialist producing crisp executive framing."""
    result: WorkerResult = {
        "worker": "writer",
        "status": "ok",
        "summary": "Drafted 3-paragraph rollout memo with risk checklist.",
    }
    return {
        "completed_workers": ["writer"],
        "worker_results": [result],
        "route_log": ["writer:ok"],
    }


def synthesizer_node(state: SupervisorState) -> dict[str, object]:
    """Dedicated prose assembler decoupled from structured routing."""
    lines = [f"Executive Brief for: {state['request']}"]
    for item in state["worker_results"]:
        lines.append(f"- [{item['worker']}] {item['summary']}")

    missing = [
        w for w in state["required_workers"] if w not in state["completed_workers"]
    ]
    if missing:
        lines.append(f"Note: Partial synthesis (skipped due to step cap: {missing}).")

    return {
        "final_answer": "\n".join(lines),
        "route_log": ["synthesizer:done"],
    }


def build_supervisor_graph():
    """Wire hub-and-spoke supervisor graph and compile it."""
    builder = StateGraph(SupervisorState)
    builder.add_node("supervisor", supervisor_node)
    builder.add_node("researcher", researcher_node)
    builder.add_node("analyst", analyst_node)
    builder.add_node("writer", writer_node)
    builder.add_node("synthesizer", synthesizer_node)

    builder.add_edge(START, "supervisor")
    # Every worker always reports back to the central supervisor.
    builder.add_edge("researcher", "supervisor")
    builder.add_edge("analyst", "supervisor")
    builder.add_edge("writer", "supervisor")
    builder.add_edge("synthesizer", END)
    return builder.compile()


def main() -> None:
    """Verify full team orchestration and max_steps graceful truncation."""
    graph = build_supervisor_graph()

    base_state: SupervisorState = {
        "request": "Q3 cloud cost optimization plan",
        "required_workers": ["researcher", "analyst", "writer"],
        "completed_workers": [],
        "active_task": "",
        "worker_results": [],
        "final_answer": "",
        "step_count": 0,
        "max_steps": 5,
        "route_log": [],
    }

    result = graph.invoke(base_state, config={"recursion_limit": 16})
    assert result["step_count"] == 3
    assert result["completed_workers"] == ["researcher", "analyst", "writer"]
    assert "$216k" in result["final_answer"]
    assert "Partial synthesis" not in result["final_answer"]
    assert result["route_log"][-1] == "synthesizer:done"

    # Enforce hard step cap: only 1 worker runs before graceful partial synthesis.
    capped = graph.invoke({**base_state, "max_steps": 1}, config={"recursion_limit": 16})
    assert capped["step_count"] == 1
    assert capped["completed_workers"] == ["researcher"]
    assert "Partial synthesis" in capped["final_answer"]
    assert "supervisor:max_steps->synthesizer" in capped["route_log"]

    print("=== Supervisor Pattern Demo (Offline) ===")
    print("Route log:", " -> ".join(result["route_log"]))
    print("Steps taken:", result["step_count"])
    print("Workers completed:", result["completed_workers"])
    print("\nFinal Synthesized Answer:\n" + result["final_answer"])
    print("\nCapped-Run Completed Workers:", capped["completed_workers"])
    print("\nAll assertions passed.")


if __name__ == "__main__":
    main()
