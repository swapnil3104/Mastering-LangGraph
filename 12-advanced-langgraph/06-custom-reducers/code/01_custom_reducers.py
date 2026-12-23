"""Offline demonstration of custom reducers and Overwrite in LangGraph (>=1.0.0).

Covers:
1. Pure, idempotent order-preserving deduplication list reducer.
2. Pure recursive deep dictionary merge reducer.
3. Bounded sliding-window event log reducer (factory pattern).
4. Monotonic max confidence score reducer.
5. Bypassing reducers cleanly with Overwrite(...) from langgraph.types.

Requires langgraph>=1.0.0. No API keys or network access required.
"""

from __future__ import annotations

from typing import Annotated, Any, Callable, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Overwrite


def dedupe_preserve_order(left: list[str] | None, right: list[str] | None) -> list[str]:
    """Merge string lists without duplicates while preserving first-seen order."""
    seen: dict[str, None] = {}
    for item in left or []:
        seen[item] = None
    for item in right or []:
        seen[item] = None
    return list(seen.keys())


def deep_merge_dicts(left: dict[str, Any] | None, right: dict[str, Any] | None) -> dict[str, Any]:
    """Recursively merge dicts without mutating either input."""
    merged = dict(left or {})
    for key, value in (right or {}).items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge_dicts(merged[key], value)
        else:
            merged[key] = value
    return merged


def make_bounded_log(limit: int) -> Callable[[list[str] | None, list[str] | None], list[str]]:
    """Create a sliding-window reducer keeping only the latest `limit` events."""

    def _bounded_append(left: list[str] | None, right: list[str] | None) -> list[str]:
        combined = (left or []) + (right or [])
        return combined[-limit:] if limit > 0 else []

    return _bounded_append


def keep_max(left: float | None, right: float | None) -> float:
    """Monotonic max reducer safe under retries and parallel reordering."""
    return max(left if left is not None else 0.0, right if right is not None else 0.0)


class ReducerState(TypedDict):
    """State using four distinct custom reducers."""

    reset_after_join: bool
    tags: Annotated[list[str], dedupe_preserve_order]
    metrics: Annotated[dict[str, Any], deep_merge_dicts]
    recent_events: Annotated[list[str], make_bounded_log(3)]
    max_score: Annotated[float, keep_max]


def branch_a(state: ReducerState) -> dict[str, object]:
    """Emit overlapping tags, nested latency metric, and score."""
    del state
    return {
        "tags": ["langgraph", "python"],
        "metrics": {"latency": {"db_ms": 12}},
        "recent_events": ["a_step_1"],
        "max_score": 0.72,
    }


def branch_b(state: ReducerState) -> dict[str, object]:
    """Emit overlapping 'python' tag, disjoint nested metrics, and higher score."""
    del state
    return {
        "tags": ["python", "rag", "cache"],
        "metrics": {"latency": {"search_ms": 45}, "counts": {"hits": 3}},
        "recent_events": ["b_step_1", "b_step_2"],
        "max_score": 0.91,
    }


def join_node(state: ReducerState) -> dict[str, object]:
    """Optionally bypass reducers with Overwrite when reset_after_join is True."""
    if state["reset_after_join"]:
        return {
            "tags": Overwrite([]),
            "metrics": Overwrite({}),
            "recent_events": Overwrite(["reset"]),
            "max_score": Overwrite(0.0),
        }
    return {"recent_events": ["final_join"]}


def build_reducer_graph():
    """Compile parallel fan-out/fan-in graph using custom reducers."""
    builder = StateGraph(ReducerState)
    builder.add_node("branch_a", branch_a)
    builder.add_node("branch_b", branch_b)
    builder.add_node("join", join_node)

    builder.add_edge(START, "branch_a")
    builder.add_edge(START, "branch_b")
    builder.add_edge("branch_a", "join")
    builder.add_edge("branch_b", "join")
    builder.add_edge("join", END)
    return builder.compile()


def main() -> None:
    """Verify pure custom reducer properties and Overwrite reset semantics."""
    # Direct unit tests for purity & idempotency
    orig = ["a", "b"]
    out = dedupe_preserve_order(orig, ["b", "c"])
    assert orig == ["a", "b"], "Reducer must not mutate left input"
    assert out == ["a", "b", "c"]
    assert dedupe_preserve_order(out, ["b", "c"]) == out, "Reducer must be idempotent"

    graph = build_reducer_graph()

    print("=== 1. Parallel Fan-Out with Custom Reducers ===")
    res = graph.invoke(
        {
            "reset_after_join": False,
            "tags": [],
            "metrics": {},
            "recent_events": [],
            "max_score": 0.0,
        }
    )
    print(f"Tags (deduped): {res['tags']}")
    print(f"Metrics (deep merged): {res['metrics']}")
    print(f"Recent events (capped at 3): {res['recent_events']}")
    print(f"Max score (monotonic): {res['max_score']}")

    assert set(res["tags"]) == {"langgraph", "python", "rag", "cache"}
    assert len(res["tags"]) == 4  # No duplicate 'python'
    assert res["metrics"] == {"latency": {"db_ms": 12, "search_ms": 45}, "counts": {"hits": 3}}
    assert len(res["recent_events"]) == 3
    assert res["recent_events"][-1] == "final_join"
    assert res["max_score"] == 0.91

    print("\n=== 2. Bypassing Reducer via Overwrite ===")
    reset_res = graph.invoke(
        {
            "reset_after_join": True,
            "tags": ["stale"],
            "metrics": {"old": 1},
            "recent_events": ["old_evt"],
            "max_score": 0.99,
        }
    )
    print(f"After reset: tags={reset_res['tags']} | max_score={reset_res['max_score']}")
    assert reset_res["tags"] == []
    assert reset_res["metrics"] == {}
    assert reset_res["recent_events"] == ["reset"]
    assert reset_res["max_score"] == 0.0

    print("All custom reducer assertions passed.")


if __name__ == "__main__":
    main()
