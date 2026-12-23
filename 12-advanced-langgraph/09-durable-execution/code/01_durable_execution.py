"""Offline demonstration of durable execution in LangGraph (>=1.0.0).

Covers:
1. Functional API (@entrypoint + @task) crash recovery where completed tasks replay
   from the checkpointer WITHOUT re-executing side effects.
2. StateGraph execution with explicit durability="sync" vs. durability="exit".

Requires langgraph>=1.0.0. No API keys or network access required.
"""

from __future__ import annotations

from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.func import entrypoint, task
from langgraph.graph import END, START, StateGraph


def demo_entrypoint_crash_recovery() -> None:
    """Prove @task memoizes completed work so resume skips task 1."""
    reserve_calls = 0
    charge_calls = 0
    simulate_crash = True

    @task
    def reserve_inventory(order_id: str) -> str:
        nonlocal reserve_calls
        reserve_calls += 1
        return f"RES-{order_id}"

    @task
    def charge_payment(reservation_id: str, idempotency_key: str) -> str:
        nonlocal charge_calls, simulate_crash
        charge_calls += 1
        if simulate_crash:
            simulate_crash = False
            raise ConnectionError("simulated payment crash before completion")
        return f"PAID:{reservation_id}:{idempotency_key}"

    checkpointer = InMemorySaver()

    @entrypoint(checkpointer=checkpointer)
    def checkout_workflow(order_id: str) -> dict[str, str]:
        # Deterministic call order ensures task memoization aligns on replay.
        res_id = reserve_inventory(order_id).result()
        receipt = charge_payment(res_id, f"idem-{order_id}").result()
        return {"reservation": res_id, "receipt": receipt}

    config = {"configurable": {"thread_id": "durable-order-100"}}

    crashed = False
    try:
        checkout_workflow.invoke("ord-100", config=config)
    except ConnectionError:
        crashed = True
        print(
            "Run 1 crashed as expected at charge_payment "
            f"(reserve_calls={reserve_calls}, charge_calls={charge_calls})"
        )

    assert crashed
    assert reserve_calls == 1
    assert charge_calls == 1

    # Resume with input=None: reserve_inventory MUST replay from checkpoint!
    result = checkout_workflow.invoke(None, config=config)
    print(f"Run 2 resumed: {result}")
    print(f"Call counts after resume: reserve_calls={reserve_calls} (replayed!), charge_calls={charge_calls}")

    assert result == {
        "reservation": "RES-ord-100",
        "receipt": "PAID:RES-ord-100:idem-ord-100",
    }
    assert reserve_calls == 1, "Completed @task must NOT re-execute on resume!"
    assert charge_calls == 2


class PipelineState(TypedDict):
    """Simple multi-step state for comparing durability modes."""

    steps: list[str]


def step_one(state: PipelineState) -> dict[str, list[str]]:
    return {"steps": state["steps"] + ["one"]}


def step_two(state: PipelineState) -> dict[str, list[str]]:
    return {"steps": state["steps"] + ["two"]}


def demo_durability_modes() -> None:
    """Compare checkpoint counts produced under durability='sync' vs 'exit'."""
    builder = StateGraph(PipelineState)
    builder.add_node("one", step_one)
    builder.add_node("two", step_two)
    builder.add_edge(START, "one")
    builder.add_edge("one", "two")
    builder.add_edge("two", END)
    graph = builder.compile(checkpointer=InMemorySaver())

    sync_cfg = {"configurable": {"thread_id": "dur-sync"}}
    sync_res = graph.invoke({"steps": []}, config=sync_cfg, durability="sync")
    sync_snaps = list(graph.get_state_history(sync_cfg))

    exit_cfg = {"configurable": {"thread_id": "dur-exit"}}
    exit_res = graph.invoke({"steps": []}, config=exit_cfg, durability="exit")
    exit_snaps = list(graph.get_state_history(exit_cfg))

    print(f"durability='sync' checkpoints recorded: {len(sync_snaps)}")
    print(f"durability='exit' checkpoints recorded: {len(exit_snaps)}")

    assert sync_res["steps"] == exit_res["steps"] == ["one", "two"]
    assert len(sync_snaps) > len(exit_snaps)


def main() -> None:
    """Run all durable execution demonstrations."""
    print("=== 1. @entrypoint / @task Crash Recovery ===")
    demo_entrypoint_crash_recovery()

    print("\n=== 2. StateGraph durability='sync' vs durability='exit' ===")
    demo_durability_modes()

    print("All durable execution assertions passed.")


if __name__ == "__main__":
    main()
