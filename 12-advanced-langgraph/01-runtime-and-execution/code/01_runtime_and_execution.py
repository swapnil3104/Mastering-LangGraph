"""Offline demonstration of LangGraph's Pregel runtime and execution model.

Covers:
1. Diamond fan-out/fan-in proving frozen snapshot visibility inside a superstep.
2. Inspecting checkpoint boundaries (step, next, values) with get_state_history().
3. Enforcing recursion_limit on cyclic graphs and catching GraphRecursionError.
4. Observing internal task scheduling via stream_mode="debug".

Requires langgraph>=1.0.0. No API keys or network access required.
"""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph


class DiamondState(TypedDict):
    """State demonstrating LastValue vs. BinaryOperatorAggregate channels."""

    value: int
    log: Annotated[list[str], operator.add]


def init_node(state: DiamondState) -> dict[str, object]:
    """Seed the initial state value before the fan-out superstep."""
    del state  # Unused: initial value is produced deterministically.
    return {"value": 1, "log": ["init:1"]}


def branch_a(state: DiamondState) -> dict[str, list[str]]:
    """Observe the frozen snapshot; cannot see branch_b's concurrent write."""
    return {"log": [f"branch_a saw value={state['value']} (log_len={len(state['log'])})"]}


def branch_b(state: DiamondState) -> dict[str, list[str]]:
    """Observe the same frozen snapshot as branch_a."""
    return {"log": [f"branch_b saw value={state['value']} (log_len={len(state['log'])})"]}


def join_node(state: DiamondState) -> dict[str, object]:
    """Run in the superstep AFTER the barrier, seeing both branch updates."""
    return {
        "value": state["value"] + 10,
        "log": [f"join saw value={state['value']} (log_len={len(state['log'])})"],
    }


def build_diamond_graph():
    """Compile the diamond graph with an in-memory checkpointer."""
    builder = StateGraph(DiamondState)
    builder.add_node("init", init_node)
    builder.add_node("branch_a", branch_a)
    builder.add_node("branch_b", branch_b)
    builder.add_node("join", join_node)

    builder.add_edge(START, "init")
    builder.add_edge("init", "branch_a")
    builder.add_edge("init", "branch_b")
    builder.add_edge("branch_a", "join")
    builder.add_edge("branch_b", "join")
    builder.add_edge("join", END)

    return builder.compile(checkpointer=InMemorySaver())


class LoopState(TypedDict):
    """Minimal counter state for testing recursion_limit."""

    count: int


def increment_node(state: LoopState) -> dict[str, int]:
    """Increment count forever to verify recursion_limit enforcement."""
    return {"count": state["count"] + 1}


def build_unbounded_loop_graph():
    """Compile a self-looping graph intended to hit GraphRecursionError."""
    builder = StateGraph(LoopState)
    builder.add_node("increment", increment_node)
    builder.add_edge(START, "increment")
    builder.add_edge("increment", "increment")
    return builder.compile(checkpointer=InMemorySaver())


def main() -> None:
    """Run all runtime and execution assertions."""
    print("=== 1. Diamond Fan-Out / Superstep Visibility ===")
    diamond = build_diamond_graph()
    config = {"configurable": {"thread_id": "runtime-demo-1"}}
    result = diamond.invoke({"value": 0, "log": []}, config=config)

    print(f"Final value: {result['value']}")
    print(f"Log entries: {result['log']}")

    assert result["value"] == 11
    assert len(result["log"]) == 4
    # Both sibling branches MUST observe the exact pre-barrier snapshot (log_len=1).
    assert any("branch_a saw value=1 (log_len=1)" == entry for entry in result["log"])
    assert any("branch_b saw value=1 (log_len=1)" == entry for entry in result["log"])
    # Join MUST execute in the next superstep and see all 3 prior entries.
    assert result["log"][-1] == "join saw value=1 (log_len=3)"

    print("\n=== 2. Checkpoint History (newest -> oldest) ===")
    history = list(diamond.get_state_history(config))
    for snap in history:
        step = snap.metadata.get("step")
        print(f"step={step:>2} | next={snap.next} | value={snap.values.get('value')}")

    # Expect steps: -1 (input), 0 (start), 1 (init), 2 (branch_a+branch_b), 3 (join).
    assert len(history) == 5
    assert history[0].next == ()
    assert history[0].metadata["step"] == 3

    print("\n=== 3. Debug Stream Task Count ===")
    debug_config = {"configurable": {"thread_id": "runtime-demo-debug"}}
    task_events = [
        event
        for event in diamond.stream(
            {"value": 0, "log": []}, config=debug_config, stream_mode="debug"
        )
        if event.get("type") == "task"
    ]
    print(f"Scheduled debug task events: {len(task_events)}")
    assert len(task_events) == 4  # init, branch_a, branch_b, join

    print("\n=== 4. Recursion Limit Enforcement ===")
    loop_graph = build_unbounded_loop_graph()
    loop_config = {"configurable": {"thread_id": "runtime-demo-loop"}, "recursion_limit": 4}
    caught = False
    try:
        loop_graph.invoke({"count": 0}, config=loop_config)
    except GraphRecursionError:
        caught = True
        last_snap = loop_graph.get_state(loop_config)
        print(f"Caught expected GraphRecursionError at limit=4 (last count={last_snap.values.get('count')})")

    assert caught, "Expected GraphRecursionError when exceeding recursion_limit=4"
    print("\nAll runtime assertions passed.")


if __name__ == "__main__":
    main()
