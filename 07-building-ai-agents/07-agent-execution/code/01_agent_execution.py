"""Lesson 07: Agent Execution — Retries, Idempotency & Partial Failure Handling.

Demonstrates resilient execution mechanics inside a LangGraph >=1.0.0 graph:
- Transient error retry (`TimeoutError` succeeds on attempt 2).
- Permanent error fail-fast (`PermissionError` stops after attempt 1).
- Idempotency ledger skipping duplicate replayed step IDs cleanly.
- Partial success summary reporting succeeded, skipped, and failed steps.

Runs completely offline with zero API keys or network access.
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph


# ---------------------------------------------------------------------------
# State & simulated external action runner
# ---------------------------------------------------------------------------
class ExecutionState(TypedDict):
    """Tracks pending execution queue, idempotency ledger, and audit log."""

    steps: list[dict[str, str]]
    cursor: int
    ledger: dict[str, str]
    results: Annotated[list[dict[str, Any]], operator.add]
    summary: str


TRANSIENT_ERRORS = (TimeoutError, ConnectionError)


class OfflineStepRunner:
    """Deterministic simulator for flaky, normal, and forbidden actions."""

    def __init__(self) -> None:
        self.calls: dict[str, int] = {}

    def run(self, action: str) -> str:
        self.calls[action] = self.calls.get(action, 0) + 1
        attempt = self.calls[action]

        if action == "fetch_profile":
            return "profile_ok"
        if action == "sync_metrics":
            # Flaky on first call, succeeds on retry.
            if attempt == 1:
                raise TimeoutError("metrics backend timed out")
            return "metrics_synced"
        if action == "export_restricted":
            # Permanent error — retrying will never help.
            raise PermissionError("forbidden export")
        return f"done:{action}"


def build_execution_graph(
    runner: OfflineStepRunner, max_attempts: int = 3
) -> Any:
    """Compile a step executor with idempotency, retries, and fault isolation."""

    def execute_next_node(state: ExecutionState) -> dict[str, Any]:
        step = state["steps"][state["cursor"]]
        key = step["id"]
        action = step["action"]
        ledger = dict(state["ledger"])

        # Idempotency check: never re-run an already-succeeded step key.
        if key in ledger:
            record = {
                "id": key,
                "action": action,
                "status": "skipped_duplicate",
                "attempts": 0,
                "detail": f"cached:{ledger[key]}",
            }
            return {"cursor": state["cursor"] + 1, "results": [record]}

        attempts = 0
        while attempts < max_attempts:
            attempts += 1
            try:
                output = runner.run(action)
                ledger[key] = output
                record = {
                    "id": key,
                    "action": action,
                    "status": "succeeded",
                    "attempts": attempts,
                    "detail": output,
                }
                return {
                    "cursor": state["cursor"] + 1,
                    "ledger": ledger,
                    "results": [record],
                }
            except TRANSIENT_ERRORS as exc:
                if attempts >= max_attempts:
                    record = {
                        "id": key,
                        "action": action,
                        "status": "failed",
                        "attempts": attempts,
                        "detail": f"{type(exc).__name__}: {exc}",
                    }
                    return {"cursor": state["cursor"] + 1, "results": [record]}
            except Exception as exc:
                # Permanent error: fail fast without wasting retries.
                record = {
                    "id": key,
                    "action": action,
                    "status": "failed",
                    "attempts": attempts,
                    "detail": f"{type(exc).__name__}: {exc}",
                }
                return {"cursor": state["cursor"] + 1, "results": [record]}

        return {"cursor": state["cursor"] + 1}

    def has_more_steps(
        state: ExecutionState,
    ) -> Literal["execute_next", "summarize"]:
        if state["cursor"] < len(state["steps"]):
            return "execute_next"
        return "summarize"

    def summarize_node(state: ExecutionState) -> dict[str, str]:
        counts = {"succeeded": 0, "skipped_duplicate": 0, "failed": 0}
        for rec in state["results"]:
            counts[rec["status"]] += 1
        outcome = (
            "partial_success"
            if counts["failed"] > 0 and counts["succeeded"] > 0
            else "failed"
            if counts["failed"] > 0
            else "success"
        )
        summary = (
            f"{counts['succeeded']} succeeded, "
            f"{counts['skipped_duplicate']} skipped_duplicate, "
            f"{counts['failed']} failed ({outcome})"
        )
        return {"summary": summary}

    builder = StateGraph(ExecutionState)
    builder.add_node("execute_next", execute_next_node)
    builder.add_node("summarize", summarize_node)

    builder.add_edge(START, "execute_next")
    builder.add_conditional_edges("execute_next", has_more_steps)
    builder.add_edge("summarize", END)
    return builder.compile()


def main() -> None:
    """Run offline execution batch verifying retries, idempotency & partial failure."""
    runner = OfflineStepRunner()
    graph = build_execution_graph(runner, max_attempts=3)

    steps = [
        {"id": "s1", "action": "fetch_profile"},
        {"id": "s2", "action": "sync_metrics"},       # Transient TimeoutError -> retry ok
        {"id": "s1", "action": "fetch_profile"},      # Duplicate replay -> skipped
        {"id": "s3", "action": "export_restricted"},  # Permanent PermissionError -> fail fast
    ]

    result = graph.invoke(
        {"steps": steps, "cursor": 0, "ledger": {}, "results": [], "summary": ""},
        config={"recursion_limit": 20},
    )

    for rec in result["results"]:
        print(
            f"{rec['id']} | status={rec['status']} | "
            f"attempts={rec['attempts']} | detail={rec['detail']}"
        )
    print(f"\nSummary: {result['summary']}")

    r0, r1, r2, r3 = result["results"]
    assert r0["status"] == "succeeded" and r0["attempts"] == 1
    assert r1["status"] == "succeeded" and r1["attempts"] == 2
    assert r2["status"] == "skipped_duplicate" and r2["attempts"] == 0
    assert r3["status"] == "failed" and r3["attempts"] == 1
    assert "partial_success" in result["summary"]
    assert runner.calls["fetch_profile"] == 1

    print("All assertions passed.")


if __name__ == "__main__":
    main()
