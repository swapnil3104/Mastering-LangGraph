"""Offline-runnable Autonomous Task Execution Agent using LangGraph >= 1.0.0.

Demonstrates:
- Dependency-aware DAG planning & scheduling.
- Hard circuit breakers (``max_steps``, ``max_cost``, ``max_replans``) via ``context_schema``.
- Risk-tiered human-in-the-loop ``interrupt()`` gate for high-risk tasks.
- Post-step verification & dynamic in-place replanning (preserving completed work).
- Checkpoint history inspection (``InMemorySaver``) & run archiving (``InMemoryStore``).

No API keys or network access required.
Run:
    pip install "langgraph>=1.0.0"
    python 15-real-world-projects/10-autonomous-task-execution-agent/code/01_autonomous_task_execution_agent.py
"""

from __future__ import annotations

import operator
from dataclasses import dataclass
from typing import Annotated, Any, Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore
from langgraph.types import Command, interrupt

TaskStatus = Literal["pending", "done", "failed", "skipped"]
RiskLevel = Literal["low", "medium", "high"]


@dataclass(frozen=True)
class ExecutionPolicy:
    org_id: str
    max_steps: int = 10
    max_cost: float = 5.0
    max_replans: int = 2
    require_hitl_for_high_risk: bool = True


class TaskItem(TypedDict):
    id: str
    action: str
    deps: list[str]
    risk: RiskLevel
    est_cost: float
    status: TaskStatus
    output: str


class AgentState(TypedDict):
    run_id: str
    goal: str
    tasks: list[TaskItem]
    current_task_id: str
    approved_task_ids: list[str]
    steps_taken: int
    cost_spent: float
    replans_used: int
    last_ok: bool
    last_error: str
    outcome: Literal["completed", "budget_exceeded", "failed", "aborted"]
    summary: str
    audit_log: Annotated[list[str], operator.add]


def _get_task(tasks: list[TaskItem], task_id: str) -> TaskItem:
    for t in tasks:
        if t["id"] == task_id:
            return t
    raise KeyError(f"Unknown task_id: {task_id}")


def _update_task(tasks: list[TaskItem], task_id: str, **updates: Any) -> list[TaskItem]:
    return [{**t, **updates} if t["id"] == task_id else t for t in tasks]


def plan_dag(state: AgentState) -> dict[str, Any]:
    """Create a dependency-aware release execution DAG."""
    tasks: list[TaskItem] = [
        {"id": "t1", "action": "run_checks", "deps": [], "risk": "low", "est_cost": 0.10, "status": "pending", "output": ""},
        {"id": "t2", "action": "build_artifact", "deps": ["t1"], "risk": "medium", "est_cost": 0.30, "status": "pending", "output": ""},
        {"id": "t3", "action": "deploy_release", "deps": ["t2"], "risk": "high", "est_cost": 0.50, "status": "pending", "output": ""},
        {"id": "t4", "action": "notify_team", "deps": ["t3"], "risk": "low", "est_cost": 0.20, "status": "pending", "output": ""},
    ]
    return {
        "tasks": tasks,
        "audit_log": [f"plan_dag: created {len(tasks)} tasks for '{state['goal']}'"],
    }


def select_next_task(
    state: AgentState,
    runtime: Runtime[ExecutionPolicy],
) -> Command[Literal["risk_gate", "execute_step", "summarize_run"]]:
    """Enforce circuit breakers and schedule the next dependency-ready task."""
    policy = runtime.context
    if state["steps_taken"] >= policy.max_steps or state["cost_spent"] >= policy.max_cost:
        return Command(
            goto="summarize_run",
            update={
                "outcome": "budget_exceeded",
                "audit_log": [f"select_next_task: budget/step cap reached (steps={state['steps_taken']}, cost={state['cost_spent']:.2f})"],
            },
        )

    status_map = {t["id"]: t["status"] for t in state["tasks"]}
    pending = [t for t in state["tasks"] if t["status"] == "pending"]
    if not pending:
        any_failed = any(t["status"] == "failed" for t in state["tasks"])
        return Command(
            goto="summarize_run",
            update={
                "outcome": "failed" if any_failed else "completed",
                "audit_log": [f"select_next_task: no pending tasks (failed={any_failed})"],
            },
        )

    ready = [
        t for t in pending
        if all(status_map.get(dep) in {"done"} for dep in t["deps"])
    ]
    if not ready:
        return Command(
            goto="summarize_run",
            update={"outcome": "failed", "audit_log": ["select_next_task: deadlock/unmet dependencies"]},
        )

    nxt = ready[0]
    if (
        nxt["risk"] == "high"
        and policy.require_hitl_for_high_risk
        and nxt["id"] not in state["approved_task_ids"]
    ):
        return Command(
            goto="risk_gate",
            update={
                "current_task_id": nxt["id"],
                "audit_log": [f"select_next_task: {nxt['id']} ({nxt['action']}) requires HITL"],
            },
        )

    return Command(
        goto="execute_step",
        update={
            "current_task_id": nxt["id"],
            "audit_log": [f"select_next_task -> execute_step {nxt['id']} ({nxt['action']})"],
        },
    )


def risk_gate(state: AgentState) -> Command[Literal["execute_step", "summarize_run"]]:
    """Pause before irreversible/high-risk steps for explicit human sign-off."""
    task = _get_task(state["tasks"], state["current_task_id"])
    decision = interrupt(
        {
            "task_id": task["id"],
            "action": task["action"],
            "risk": task["risk"],
            "est_cost": task["est_cost"],
        }
    )
    if decision.get("approved") is True:
        return Command(
            goto="execute_step",
            update={
                "approved_task_ids": [*state["approved_task_ids"], task["id"]],
                "audit_log": [f"risk_gate: approved {task['id']}"],
            },
        )
    return Command(
        goto="summarize_run",
        update={"outcome": "aborted", "audit_log": [f"risk_gate: rejected {task['id']}"]},
    )


def execute_step(state: AgentState) -> dict[str, Any]:
    """Run mock action with cost tracking; simulate a recoverable webhook outage on notify_team."""
    task = _get_task(state["tasks"], state["current_task_id"])
    action = task["action"]
    if action == "notify_team":
        ok = False
        error = "Webhook 503 outage"
        output = ""
    else:
        ok = True
        error = ""
        output = f"{action} succeeded"

    return {
        "steps_taken": state["steps_taken"] + 1,
        "cost_spent": round(state["cost_spent"] + task["est_cost"], 2),
        "last_ok": ok,
        "last_error": error,
        "tasks": _update_task(state["tasks"], task["id"], output=output),
        "audit_log": [f"execute_step[{task['id']}:{action}]: ok={ok} cost=${task['est_cost']:.2f}"],
    }


def verify_step(
    state: AgentState,
    runtime: Runtime[ExecutionPolicy],
) -> Command[Literal["select_next_task", "replan", "summarize_run"]]:
    """Verify post-condition and trigger dynamic replanning on recoverable failure."""
    tid = state["current_task_id"]
    if state["last_ok"]:
        return Command(
            goto="select_next_task",
            update={
                "tasks": _update_task(state["tasks"], tid, status="done", output="ok"),
                "last_error": "",
                "audit_log": [f"verify_step[{tid}]: verified done"],
            },
        )

    if state["replans_used"] < runtime.context.max_replans:
        return Command(
            goto="replan",
            update={"audit_log": [f"verify_step[{tid}]: failed ({state['last_error']}) -> replan"]},
        )

    return Command(
        goto="summarize_run",
        update={
            "tasks": _update_task(state["tasks"], tid, status="failed", output=state["last_error"]),
            "outcome": "failed",
            "audit_log": [f"verify_step[{tid}]: replans exhausted -> failed"],
        },
    )


def replan(state: AgentState) -> dict[str, Any]:
    """Mark failed task skipped and inject a fallback task inheriting satisfied deps."""
    failed_task = _get_task(state["tasks"], state["current_task_id"])
    updated = _update_task(
        state["tasks"],
        failed_task["id"],
        status="skipped",
        output=f"skipped: {state['last_error']}",
    )
    fallback_id = f"{failed_task['id']}b"
    fallback_task: TaskItem = {
        "id": fallback_id,
        "action": "notify_email_fallback" if failed_task["action"] == "notify_team" else f"fallback_{failed_task['action']}",
        "deps": list(failed_task["deps"]),
        "risk": "low",
        "est_cost": 0.10,
        "status": "pending",
        "output": "",
    }
    return {
        "tasks": [*updated, fallback_task],
        "replans_used": state["replans_used"] + 1,
        "last_error": "",
        "audit_log": [f"replan: skipped {failed_task['id']}, injected {fallback_id} ({fallback_task['action']})"],
    }


def summarize_run(state: AgentState, runtime: Runtime[ExecutionPolicy]) -> dict[str, Any]:
    """Build final execution report and archive run metadata in Store."""
    assert runtime.store is not None
    task_lines = "\n".join(
        f"  - [{t['status']}] {t['id']} {t['action']} ({t['output']})"
        for t in state["tasks"]
    )
    summary = (
        f"Goal: {state['goal']}\n"
        f"Outcome: {state['outcome']} | Steps: {state['steps_taken']} | "
        f"Cost: ${state['cost_spent']:.2f} | Replans: {state['replans_used']}\n"
        f"{task_lines}"
    )
    runtime.store.put(
        ("runs", runtime.context.org_id, "history"),
        state["run_id"],
        {
            "goal": state["goal"],
            "outcome": state["outcome"],
            "steps": state["steps_taken"],
            "cost": state["cost_spent"],
            "replans": state["replans_used"],
        },
    )
    return {"summary": summary, "audit_log": ["summarize_run: archived to Store"]}


def build_autonomous_graph() -> tuple[Any, InMemoryStore]:
    store = InMemoryStore()
    builder = StateGraph(AgentState, context_schema=ExecutionPolicy)
    builder.add_node("plan_dag", plan_dag)
    builder.add_node("select_next_task", select_next_task)
    builder.add_node("risk_gate", risk_gate)
    builder.add_node("execute_step", execute_step)
    builder.add_node("verify_step", verify_step)
    builder.add_node("replan", replan)
    builder.add_node("summarize_run", summarize_run)

    builder.add_edge(START, "plan_dag")
    builder.add_edge("plan_dag", "select_next_task")
    builder.add_edge("execute_step", "verify_step")
    builder.add_edge("replan", "select_next_task")
    builder.add_edge("summarize_run", END)

    graph = builder.compile(checkpointer=InMemorySaver(), store=store)
    return graph, store


def main() -> None:
    graph, store = build_autonomous_graph()
    policy = ExecutionPolicy(org_id="acme-eng", max_steps=10, max_cost=5.0, max_replans=2)
    cfg = {"configurable": {"thread_id": "auto-run-001"}}
    initial: AgentState = {
        "run_id": "run-001",
        "goal": "Execute safe production release v2.1",
        "tasks": [],
        "current_task_id": "",
        "approved_task_ids": [],
        "steps_taken": 0,
        "cost_spent": 0.0,
        "replans_used": 0,
        "last_ok": True,
        "last_error": "",
        "outcome": "completed",
        "summary": "",
        "audit_log": [],
    }

    paused = graph.invoke(initial, config=cfg, context=policy)
    assert "__interrupt__" in paused, "Expected HITL gate before deploy_release"
    gate_payload = paused["__interrupt__"][0].value
    print(f"[HITL Gate] High-risk task paused: {gate_payload}")
    assert gate_payload["task_id"] == "t3" and gate_payload["action"] == "deploy_release"

    final = graph.invoke(Command(resume={"approved": True}), config=cfg, context=policy)
    print("\n=== Autonomous Execution Summary ===")
    print(final["summary"])

    archived = store.search(("runs", "acme-eng", "history"))
    history = list(graph.get_state_history(cfg))
    print(f"\nArchived runs in Store: {len(archived)} | Checkpoints recorded: {len(history)}")

    assert final["outcome"] == "completed"
    assert final["replans_used"] == 1
    assert final["steps_taken"] == 5  # t1, t2, t3, failed t4, fallback t4b
    assert final["cost_spent"] == 1.20  # 0.10 + 0.30 + 0.50 + 0.20 + 0.10
    assert final["cost_spent"] <= policy.max_cost
    assert any(t["id"] == "t4" and t["status"] == "skipped" for t in final["tasks"])
    assert any(t["id"] == "t4b" and t["status"] == "done" for t in final["tasks"])
    assert len(archived) == 1
    assert len(history) >= 10
    print("All assertions passed.")


if __name__ == "__main__":
    main()
