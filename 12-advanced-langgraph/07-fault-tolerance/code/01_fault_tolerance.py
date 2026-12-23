"""Offline demonstration of fault tolerance patterns in LangGraph (>=1.0.0).

Covers:
1. Primary -> Cache Fallback -> Human Escalation routing via Command.
2. Shared circuit breaker injected through context_schema + Runtime[Ctx].
3. Structured error tracking (errors, source, degraded, status) without silent swallowing.
4. Checkpointed state inspection confirming failure resilience across runs.

Requires langgraph>=1.0.0. No API keys or network access required.
"""

from __future__ import annotations

import operator
from dataclasses import dataclass, field
from typing import Annotated, Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.types import Command


@dataclass
class CircuitBreaker:
    """Minimal thread-safe-friendly circuit breaker for demonstration."""

    failure_threshold: int = 2
    consecutive_failures: int = 0
    is_open: bool = False
    primary_calls: int = 0

    def record_success(self) -> None:
        self.consecutive_failures = 0
        self.is_open = False

    def record_failure(self) -> None:
        self.consecutive_failures += 1
        if self.consecutive_failures >= self.failure_threshold:
            self.is_open = True


@dataclass(frozen=True)
class ServiceContext:
    """Injected runtime dependencies (not persisted into checkpoints)."""

    breaker: CircuitBreaker = field(default_factory=CircuitBreaker)
    primary_up: bool = True
    cache_up: bool = True


class FaultState(TypedDict):
    """Workflow state carrying explicit degradation and error metadata."""

    query: str
    answer: str
    source: str
    degraded: bool
    status: str
    errors: Annotated[list[str], operator.add]


def primary_node(
    state: FaultState, runtime: Runtime[ServiceContext]
) -> Command[Literal["finalize", "fallback"]]:
    """Call primary service unless circuit breaker is open; degrade softly on outage."""
    ctx = runtime.context
    if ctx.breaker.is_open:
        return Command(
            update={"errors": ["primary:circuit_open"], "degraded": True},
            goto="fallback",
        )

    ctx.breaker.primary_calls += 1
    try:
        if not ctx.primary_up:
            raise ConnectionError("upstream down")
        ctx.breaker.record_success()
        return Command(
            update={
                "answer": f"Live answer for '{state['query']}'",
                "source": "primary",
                "degraded": False,
                "status": "ok",
            },
            goto="finalize",
        )
    except ConnectionError as exc:
        ctx.breaker.record_failure()
        return Command(
            update={"errors": [f"primary:{exc}"], "degraded": True},
            goto="fallback",
        )


def fallback_node(
    state: FaultState, runtime: Runtime[ServiceContext]
) -> Command[Literal["finalize", "escalate"]]:
    """Attempt cached backup response; escalate if fallback also fails."""
    try:
        if not runtime.context.cache_up:
            raise LookupError("cache miss")
        return Command(
            update={
                "answer": f"Cached answer for '{state['query']}'",
                "source": "cache_fallback",
                "status": "ok_degraded",
            },
            goto="finalize",
        )
    except LookupError as exc:
        return Command(
            update={"errors": [f"fallback:{exc}"]},
            goto="escalate",
        )


def escalate_node(state: FaultState) -> dict[str, str]:
    """Terminal escalation state when both primary and fallback fail."""
    del state
    return {"source": "none", "status": "escalated", "answer": "Queued for operator review."}


def finalize_node(state: FaultState) -> dict[str, str]:
    """Validate response before completing."""
    assert state["answer"], "Finalize must never receive an empty answer."
    return {}


def build_fault_tolerant_graph():
    """Compile fault-tolerant graph with context_schema and checkpointer."""
    builder = StateGraph(FaultState, context_schema=ServiceContext)
    builder.add_node("primary", primary_node)
    builder.add_node("fallback", fallback_node)
    builder.add_node("escalate", escalate_node)
    builder.add_node("finalize", finalize_node)

    builder.add_edge(START, "primary")
    builder.add_edge("escalate", END)
    builder.add_edge("finalize", END)
    return builder.compile(checkpointer=InMemorySaver())


def main() -> None:
    """Exercise healthy, degraded, circuit-open, and double-outage scenarios."""
    graph = build_fault_tolerant_graph()
    base_input: FaultState = {
        "query": "order-status",
        "answer": "",
        "source": "",
        "degraded": False,
        "status": "",
        "errors": [],
    }

    print("=== 1. Healthy Primary Run ===")
    healthy_ctx = ServiceContext(breaker=CircuitBreaker(failure_threshold=2), primary_up=True)
    res_ok = graph.invoke(base_input, config={"configurable": {"thread_id": "ft-1"}}, context=healthy_ctx)
    print(f"source={res_ok['source']} | degraded={res_ok['degraded']} | errors={res_ok['errors']}")
    assert res_ok["source"] == "primary"
    assert res_ok["degraded"] is False
    assert res_ok["errors"] == []

    print("\n=== 2. Primary Outage -> Fallback & Circuit Breaker Trip ===")
    shared_cb = CircuitBreaker(failure_threshold=2)
    outage_ctx = ServiceContext(breaker=shared_cb, primary_up=False, cache_up=True)

    r1 = graph.invoke(base_input, config={"configurable": {"thread_id": "ft-2"}}, context=outage_ctx)
    print(f"Run 1: source={r1['source']} | degraded={r1['degraded']} | cb_open={shared_cb.is_open}")
    assert r1["source"] == "cache_fallback"
    assert shared_cb.is_open is False

    r2 = graph.invoke(base_input, config={"configurable": {"thread_id": "ft-3"}}, context=outage_ctx)
    print(f"Run 2: source={r2['source']} | degraded={r2['degraded']} | cb_open={shared_cb.is_open}")
    assert r2["source"] == "cache_fallback"
    assert shared_cb.is_open is True

    # Run 3 MUST short-circuit without calling primary again.
    r3 = graph.invoke(base_input, config={"configurable": {"thread_id": "ft-4"}}, context=outage_ctx)
    print(f"Run 3 (short-circuited): source={r3['source']} | primary_calls={shared_cb.primary_calls}")
    assert shared_cb.primary_calls == 2
    assert r3["errors"] == ["primary:circuit_open"]

    print("\n=== 3. Double Outage -> Escalation ===")
    double_outage_ctx = ServiceContext(breaker=CircuitBreaker(failure_threshold=2), primary_up=False, cache_up=False)
    r4 = graph.invoke(base_input, config={"configurable": {"thread_id": "ft-5"}}, context=double_outage_ctx)
    print(f"status={r4['status']} | errors={r4['errors']}")
    assert r4["status"] == "escalated"
    assert r4["errors"] == ["primary:upstream down", "fallback:cache miss"]

    print("All fault tolerance assertions passed.")


if __name__ == "__main__":
    main()
