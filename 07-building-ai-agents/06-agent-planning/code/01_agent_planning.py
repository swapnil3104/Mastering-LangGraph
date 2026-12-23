"""Lesson 06: Agent Planning — Plan-and-Execute with Dynamic Re-Planning.

Demonstrates how to separate high-level planning from step execution in
LangGraph >=1.0.0 using:
- Replaceable `plan: list[str]` vs. append-only `past_steps` (`operator.add`).
- A `replanner` node using `Command[Literal["executor", "__end__"]]` that
  dynamically inserts a deploy check when metrics reveal degradation.
- Bounded `max_replans` guard so planning cannot churn indefinitely.

Runs completely offline with deterministic fake functions.
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command


# ---------------------------------------------------------------------------
# Offline service telemetry
# ---------------------------------------------------------------------------
METRICS: dict[str, str] = {
    "payments": "healthy (18ms)",
    "search": "degraded (420ms)",
}
INCIDENTS: dict[str, str] = {
    "payments": "0 open",
    "search": "0 open",
}
DEPLOYS: dict[str, str] = {
    "payments": "v1.9.0 (3d ago)",
    "search": "v2.4.1 (30m ago)",
}


# ---------------------------------------------------------------------------
# State schema
# ---------------------------------------------------------------------------
class PlanExecuteState(TypedDict):
    """Separates mutable remaining `plan` from append-only `past_steps`."""

    service: str
    plan: list[str]
    past_steps: Annotated[list[tuple[str, str]], operator.add]
    replan_count: int
    max_replans: int
    response: str


# ---------------------------------------------------------------------------
# Planner, Executor, Re-Planner nodes
# ---------------------------------------------------------------------------
def planner_node(state: PlanExecuteState) -> dict[str, Any]:
    """Generate the initial 3-step audit plan."""
    svc = state["service"]
    initial_plan = [
        f"check_metrics:{svc}",
        f"check_incidents:{svc}",
        f"draft_report:{svc}",
    ]
    return {"plan": initial_plan}


def executor_node(state: PlanExecuteState) -> dict[str, Any]:
    """Pop and execute the next pending step from the plan."""
    if not state["plan"]:
        return {}

    step = state["plan"][0]
    remaining = state["plan"][1:]
    action, svc = step.split(":", maxsplit=1)

    if action == "check_metrics":
        result = f"metrics={METRICS.get(svc, 'unknown')}"
    elif action == "check_incidents":
        result = f"incidents={INCIDENTS.get(svc, 'unknown')}"
    elif action == "check_recent_deploy":
        result = f"deploy={DEPLOYS.get(svc, 'unknown')}"
    elif action == "draft_report":
        prior = dict(state["past_steps"])
        degraded = "degraded" in prior.get(f"check_metrics:{svc}", "")
        result = "summary=hold" if degraded else "summary=ready"
    else:
        result = f"unsupported_action={action}"

    return {
        "plan": remaining,
        "past_steps": [(step, result)],
    }


def replanner_node(
    state: PlanExecuteState,
) -> Command[Literal["executor", "__end__"]]:
    """Inspect observations; dynamically insert remediation/checks or finalize."""
    svc = state["service"]
    completed_map = dict(state["past_steps"])
    remaining = list(state["plan"])
    deploy_step = f"check_recent_deploy:{svc}"

    # Adaptive re-plan: if metrics are degraded and deploy wasn't checked yet,
    # insert a deploy check right before the final report.
    metrics_obs = completed_map.get(f"check_metrics:{svc}", "")
    needs_deploy_check = (
        "degraded" in metrics_obs
        and deploy_step not in completed_map
        and deploy_step not in remaining
        and state["replan_count"] < state["max_replans"]
    )
    if needs_deploy_check:
        remaining.insert(0, deploy_step)
        return Command(
            update={"plan": remaining, "replan_count": state["replan_count"] + 1},
            goto="executor",
        )

    if remaining:
        return Command(goto="executor")

    # All plan steps complete -> synthesize final report.
    details = " | ".join(result for _, result in state["past_steps"])
    return Command(
        update={"response": f"Audit for '{svc}': {details}"},
        goto=END,
    )


def build_planning_graph() -> Any:
    """Compile the Plan-and-Execute + Re-Planner graph."""
    builder = StateGraph(PlanExecuteState)
    builder.add_node("planner", planner_node)
    builder.add_node("executor", executor_node)
    builder.add_node("replanner", replanner_node)

    builder.add_edge(START, "planner")
    builder.add_edge("planner", "executor")
    builder.add_edge("executor", "replanner")
    # replanner routes dynamically via Command[Literal["executor", "__end__"]].
    return builder.compile()


def main() -> None:
    """Verify both static completion and adaptive re-planning offline."""
    graph = build_planning_graph()

    print("=== 1. Healthy Service (no replan needed) ===")
    ok_res = graph.invoke(
        {
            "service": "payments",
            "plan": [],
            "past_steps": [],
            "replan_count": 0,
            "max_replans": 2,
            "response": "",
        },
        config={"recursion_limit": 20},
    )
    print(f"Steps executed: {len(ok_res['past_steps'])} | Replans: {ok_res['replan_count']}")
    print("Final:", ok_res["response"])
    assert len(ok_res["past_steps"]) == 3
    assert ok_res["replan_count"] == 0
    assert "summary=ready" in ok_res["response"]

    print("\n=== 2. Degraded Service (dynamic replan inserts deploy check) ===")
    deg_res = graph.invoke(
        {
            "service": "search",
            "plan": [],
            "past_steps": [],
            "replan_count": 0,
            "max_replans": 2,
            "response": "",
        },
        config={"recursion_limit": 20},
    )
    ran_names = [step for step, _ in deg_res["past_steps"]]
    print(f"Steps executed: {len(deg_res['past_steps'])} | Replans: {deg_res['replan_count']}")
    print("Ran steps:", ran_names)
    print("Final:", deg_res["response"])
    assert len(deg_res["past_steps"]) == 4
    assert deg_res["replan_count"] == 1
    assert "check_recent_deploy:search" in ran_names
    assert "v2.4.1" in deg_res["response"]
    assert "summary=hold" in deg_res["response"]

    print("\nAll assertions passed.")


if __name__ == "__main__":
    main()
