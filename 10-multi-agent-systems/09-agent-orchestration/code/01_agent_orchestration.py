"""Runnable offline Agent Orchestration example (langgraph >= 1.0.0).

Implements a DAG-based Plan-Execute-Replan orchestrator with zero API keys:
    START -> planner -> scheduler --(Send ready wave)--> execute_step -> scheduler
                                  --(step failed)------> replanner    -> scheduler
                                  --(done / abort)-----> synthesizer  -> END

Key concepts illustrated:
    1. Pure DAG helpers (cycle detection, ready-wave calculation).
    2. Keyed upsert reducer (merge_steps_by_id) for safe parallel wave merges.
    3. Parallel wave dispatch via Send() honoring depends_on prerequisites.
    4. Bounded surgical replanning preserving already completed work.
    5. Cancellation flag for clean early abort.
"""

from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

StepStatus = Literal["pending", "done", "failed", "skipped"]


class PlanStep(TypedDict):
    """One node inside the orchestrated task DAG."""

    step_id: str
    owner: str
    action: str
    depends_on: list[str]
    status: StepStatus
    result: str


def merge_steps_by_id(
    existing: list[PlanStep],
    incoming: list[PlanStep],
) -> list[PlanStep]:
    """Pure upsert reducer preserving order while updating step statuses safely."""
    by_id: dict[str, PlanStep] = {s["step_id"]: s for s in existing}
    for step in incoming:
        by_id[step["step_id"]] = step
    return list(by_id.values())


def has_dependency_cycle(steps: list[PlanStep]) -> bool:
    """Return True if the plan DAG contains any circular dependency."""
    adj = {s["step_id"]: s["depends_on"] for s in steps}
    visiting: set[str] = set()
    visited: set[str] = set()

    def dfs(node: str) -> bool:
        if node in visiting:
            return True
        if node in visited:
            return False
        visiting.add(node)
        for dep in adj.get(node, []):
            if dfs(dep):
                return True
        visiting.remove(node)
        visited.add(node)
        return False

    return any(dfs(sid) for sid in adj)


def get_ready_steps(steps: list[PlanStep]) -> list[PlanStep]:
    """Return all pending steps whose prerequisites are done or skipped."""
    satisfied = {
        s["step_id"] for s in steps if s["status"] in ("done", "skipped")
    }
    return [
        s
        for s in steps
        if s["status"] == "pending" and all(dep in satisfied for dep in s["depends_on"])
    ]


class OrchestrationState(TypedDict):
    """Global orchestration state across waves and replans."""

    goal: str
    plan: Annotated[list[PlanStep], merge_steps_by_id]
    waves_executed: int
    max_waves: int
    replan_count: int
    max_replans: int
    cancelled: bool
    final_summary: str
    events: Annotated[list[str], operator.add]


class StepPayload(TypedDict):
    """Isolated payload handed to one parallel execute_step worker."""

    step: PlanStep


def planner_node(state: OrchestrationState) -> dict[str, object]:
    """Generate and validate the initial task DAG."""
    if state["cancelled"]:
        return {"events": ["planner:cancelled_early"]}

    initial_plan: list[PlanStep] = [
        {
            "step_id": "s1",
            "owner": "db_agent",
            "action": "Validate target database schema",
            "depends_on": [],
            "status": "pending",
            "result": "",
        },
        {
            "step_id": "s2",
            "owner": "auth_agent",
            "action": "Verify RBAC roles",
            "depends_on": [],
            "status": "pending",
            "result": "",
        },
        {
            "step_id": "s3",
            "owner": "sync_agent",
            "action": "Sync external warehouse (simulates failure)",
            "depends_on": ["s1", "s2"],
            "status": "pending",
            "result": "",
        },
        {
            "step_id": "s4",
            "owner": "reporter",
            "action": "Produce migration readiness brief",
            "depends_on": ["s3"],
            "status": "pending",
            "result": "",
        },
    ]
    if has_dependency_cycle(initial_plan):
        raise ValueError("Generated plan contains a dependency cycle.")
    return {"plan": initial_plan, "events": ["planner:created_4_step_dag"]}


def scheduler_tick_node(state: OrchestrationState) -> dict[str, object]:
    """Lightweight wave counter tick so routing stays a pure conditional edge."""
    if state["cancelled"]:
        return {}
    if get_ready_steps(state["plan"]):
        return {"waves_executed": state["waves_executed"] + 1}
    return {}


def route_next_wave(
    state: OrchestrationState,
) -> list[Send] | Literal["replanner", "synthesizer"]:
    """Choose next parallel wave via Send, trigger replan, or finalize cleanly."""
    if state["cancelled"]:
        return "synthesizer"

    failed = [s for s in state["plan"] if s["status"] == "failed"]
    if failed and state["replan_count"] < state["max_replans"]:
        return "replanner"

    if state["waves_executed"] > state["max_waves"]:
        return "synthesizer"

    ready = get_ready_steps(state["plan"])
    if not ready:
        return "synthesizer"

    return [Send("execute_step", {"step": step}) for step in ready]


def execute_step_node(payload: StepPayload) -> dict[str, object]:
    """Execute one isolated step; simulate failure on s3 to demonstrate replanning."""
    step = dict(payload["step"])
    sid = step["step_id"]

    if sid == "s1":
        step["status"] = "done"
        step["result"] = "schema: 12 tables validated"
    elif sid == "s2":
        step["status"] = "done"
        step["result"] = "auth: RBAC roles verified"
    elif sid == "s3":
        step["status"] = "failed"
        step["result"] = "transient error: external warehouse unreachable"
    elif sid == "s3_fallback":
        step["status"] = "done"
        step["result"] = "fallback: cached snapshot loaded"
    else:
        step["status"] = "done"
        step["result"] = "reporter: migration readiness brief complete"

    return {
        "plan": [step],  # Upserted cleanly by merge_steps_by_id!
        "events": [f"exec:{sid}:{step['status']}"],
    }


def replanner_node(state: OrchestrationState) -> dict[str, object]:
    """Surgically replace failed s3 with s3_fallback while keeping s1/s2 done."""
    updates: list[PlanStep] = []
    for step in state["plan"]:
        if step["step_id"] == "s3" and step["status"] == "failed":
            updates.append(
                {
                    **step,
                    "status": "skipped",
                    "result": "replaced by s3_fallback after failure",
                }
            )
            updates.append(
                {
                    "step_id": "s3_fallback",
                    "owner": "cache_agent",
                    "action": "Load verified cached snapshot",
                    "depends_on": ["s1", "s2"],
                    "status": "pending",
                    "result": "",
                }
            )
        elif step["step_id"] == "s4":
            updates.append({**step, "depends_on": ["s3_fallback"]})

    return {
        "plan": updates,
        "replan_count": state["replan_count"] + 1,
        "events": ["replanner:inserted_s3_fallback"],
    }


def synthesizer_node(state: OrchestrationState) -> dict[str, object]:
    """Produce final structured summary covering done, skipped, and abort states."""
    if state["cancelled"]:
        return {
            "final_summary": "Aborted cleanly: cancelled flag set.",
            "events": ["synthesizer:cancelled"],
        }

    lines = [
        f"Goal: {state['goal']}",
        f"Waves executed: {state['waves_executed']} | Replans used: {state['replan_count']}",
    ]
    for s in state["plan"]:
        lines.append(f"- [{s['step_id']}] {s['status']:7s} | {s['result']}")
    return {
        "final_summary": "\n".join(lines),
        "events": ["synthesizer:done"],
    }


def build_orchestration_graph():
    builder = StateGraph(OrchestrationState)
    builder.add_node("planner", planner_node)
    builder.add_node("scheduler", scheduler_tick_node)
    builder.add_node("execute_step", execute_step_node)
    builder.add_node("replanner", replanner_node)
    builder.add_node("synthesizer", synthesizer_node)

    builder.add_edge(START, "planner")
    builder.add_edge("planner", "scheduler")
    builder.add_conditional_edges(
        "scheduler",
        route_next_wave,
        ["execute_step", "replanner", "synthesizer"],
    )
    builder.add_edge("execute_step", "scheduler")
    builder.add_edge("replanner", "scheduler")
    builder.add_edge("synthesizer", END)
    return builder.compile()


def _base_state(cancelled: bool = False) -> OrchestrationState:
    return {
        "goal": "Prepare production database migration",
        "plan": [],
        "waves_executed": 0,
        "max_waves": 8,
        "replan_count": 0,
        "max_replans": 2,
        "cancelled": cancelled,
        "final_summary": "",
        "events": [],
    }


def main() -> None:
    """Validate cycle detection, DAG wave execution, replanning, and cancellation."""
    # Standalone cycle check.
    cyclic_plan: list[PlanStep] = [
        {"step_id": "a", "owner": "x", "action": "", "depends_on": ["b"], "status": "pending", "result": ""},
        {"step_id": "b", "owner": "x", "action": "", "depends_on": ["a"], "status": "pending", "result": ""},
    ]
    assert has_dependency_cycle(cyclic_plan) is True

    graph = build_orchestration_graph()
    res = graph.invoke(_base_state(), config={"recursion_limit": 24, "max_concurrency": 4})

    by_id = {s["step_id"]: s for s in res["plan"]}
    assert by_id["s1"]["status"] == "done"
    assert by_id["s2"]["status"] == "done"
    assert by_id["s3"]["status"] == "skipped"
    assert by_id["s3_fallback"]["status"] == "done"
    assert by_id["s4"]["status"] == "done"
    assert res["replan_count"] == 1
    assert "replanner:inserted_s3_fallback" in res["events"]

    # Cancellation short-circuits cleanly before running any step.
    cancelled_res = graph.invoke(_base_state(cancelled=True), config={"recursion_limit": 12})
    assert "Aborted cleanly" in cancelled_res["final_summary"]
    assert cancelled_res["waves_executed"] == 0

    print("=== Agent Orchestration (Plan-Execute-Replan DAG) Demo (Offline) ===")
    print(res["final_summary"])
    print("\nCancelled run:", cancelled_res["final_summary"])
    print("\nAll assertions passed.")


if __name__ == "__main__":
    main()
