"""Loops and Cycles in LangGraph (v1.0+, offline, zero API keys).

Demonstrates:
1. A bounded draft -> evaluate -> refine cycle with ``add_conditional_edges``.
2. Dual termination: quality threshold met OR ``attempts >= max_attempts``.
3. Accumulating feedback history via ``Annotated[list[str], operator.add]``.
4. Distinguishing graceful max-attempts exit from ``GraphRecursionError``.
"""

from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph


class DraftState(TypedDict):
    """State schema for the bounded draft-evaluate-refine cycle."""

    topic: str
    required_sections: list[str]
    draft: str
    attempts: int
    max_attempts: int
    passed: bool
    missing_sections: list[str]
    feedback_log: Annotated[list[str], operator.add]
    status: str
    trace: Annotated[list[str], operator.add]


def draft_or_refine(state: DraftState) -> dict[str, object]:
    """Generate the initial draft or add one missing section per refinement pass."""
    attempt = state["attempts"] + 1

    if attempt == 1:
        draft = f"# {state['topic']}\n\n## Overview\nSummary for {state['topic']}."
    else:
        # Simulate an iterative refiner that resolves one missing section at a time.
        # Unresolvable sections starting with 'UNSUPPORTED' remain missing to test max_attempts.
        fixable = [s for s in state["missing_sections"] if not s.startswith("UNSUPPORTED")]
        if fixable:
            next_section = fixable[0]
            draft = f"{state['draft']}\n\n## {next_section}\nDetails for {next_section}."
        else:
            draft = state["draft"]

    return {
        "draft": draft,
        "attempts": attempt,
        "trace": ["draft_or_refine"],
    }


def evaluate_draft(state: DraftState) -> dict[str, object]:
    """Check whether all required Markdown sections exist in the current draft."""
    missing = [
        sec for sec in state["required_sections"]
        if f"## {sec}" not in state["draft"]
    ]
    passed = len(missing) == 0
    feedback = (
        f"Attempt {state['attempts']}: PASSED"
        if passed
        else f"Attempt {state['attempts']}: missing {', '.join(missing)}"
    )
    return {
        "passed": passed,
        "missing_sections": missing,
        "feedback_log": [feedback],
        "trace": ["evaluate"],
    }


def route_after_eval(state: DraftState) -> Literal["accept", "refine", "max_attempts"]:
    """Pure three-way router enforcing bounded loop execution."""
    if state["passed"]:
        return "accept"
    if state["attempts"] >= state["max_attempts"]:
        return "max_attempts"
    return "refine"


def finalize_success(state: DraftState) -> dict[str, object]:
    """Mark workflow as successfully converged."""
    return {"status": "PASSED", "trace": ["finalize"]}


def finalize_max_attempts(state: DraftState) -> dict[str, object]:
    """Graceful exit when the attempt budget is exhausted before passing."""
    return {"status": "MAX_ATTEMPTS", "trace": ["finalize"]}


def build_cycle_graph():
    """Compile the bounded draft-evaluate-refine workflow."""
    builder = StateGraph(DraftState)
    builder.add_node("draft_or_refine", draft_or_refine)
    builder.add_node("evaluate", evaluate_draft)
    builder.add_node("finalize_success", finalize_success)
    builder.add_node("finalize_max_attempts", finalize_max_attempts)

    builder.add_edge(START, "draft_or_refine")
    builder.add_edge("draft_or_refine", "evaluate")
    builder.add_conditional_edges(
        "evaluate",
        route_after_eval,
        {
            "accept": "finalize_success",
            "refine": "draft_or_refine",  # Backward edge creates the cycle.
            "max_attempts": "finalize_max_attempts",
        },
    )
    builder.add_edge("finalize_success", END)
    builder.add_edge("finalize_max_attempts", END)
    return builder.compile()


def _make_state(topic: str, required: list[str], max_attempts: int) -> DraftState:
    return {
        "topic": topic,
        "required_sections": required,
        "draft": "",
        "attempts": 0,
        "max_attempts": max_attempts,
        "passed": False,
        "missing_sections": [],
        "feedback_log": [],
        "status": "",
        "trace": [],
    }


if __name__ == "__main__":
    graph = build_cycle_graph()

    print("=== Bounded Cycle Results ===")

    # Case 1: Converges on attempt 3 (Overview exists in attempt 1; adds Architecture, Testing).
    ok_res = graph.invoke(
        _make_state("LangGraph Cycles", ["Overview", "Architecture", "Testing"], max_attempts=4),
        config={"recursion_limit": 15},
    )
    print(f"  [converges]    status={ok_res['status']:12s} attempts={ok_res['attempts']}/{ok_res['max_attempts']} | trace={ok_res['trace']}")
    assert ok_res["status"] == "PASSED"
    assert ok_res["attempts"] == 3
    assert ok_res["missing_sections"] == []
    assert len(ok_res["feedback_log"]) == 3

    # Case 2: Impossible requirement hits graceful MAX_ATTEMPTS exit (does NOT raise).
    cap_res = graph.invoke(
        _make_state("Blocked Doc", ["Overview", "UNSUPPORTED_SECTION"], max_attempts=3),
        config={"recursion_limit": 15},
    )
    print(f"  [max_attempts] status={cap_res['status']:12s} attempts={cap_res['attempts']}/{cap_res['max_attempts']} | trace={cap_res['trace']}")
    assert cap_res["status"] == "MAX_ATTEMPTS"
    assert cap_res["attempts"] == 3
    assert cap_res["missing_sections"] == ["UNSUPPORTED_SECTION"]

    # Case 3: Tight recursion_limit triggers GraphRecursionError (superstep guardrail).
    caught = False
    try:
        graph.invoke(
            _make_state("Too Tight", ["Overview", "A", "B", "C"], max_attempts=5),
            config={"recursion_limit": 3},
        )
    except GraphRecursionError:
        caught = True
        print("  [recursion]    Caught GraphRecursionError as expected at recursion_limit=3")
    assert caught

    print("\nAll assertions passed.")
