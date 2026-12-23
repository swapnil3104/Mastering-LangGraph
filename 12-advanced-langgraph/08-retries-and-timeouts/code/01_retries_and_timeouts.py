"""Offline demonstration of retries, caching, and timeouts in LangGraph (>=1.0.0).

Covers:
1. RetryPolicy recovering from transient ConnectionError failures.
2. Selective retry_on failing fast on permanent ValueError (attempt 1 only).
3. CachePolicy + InMemoryCache preventing redundant node execution.
4. Async node timeout guard via asyncio.wait_for combined with RetryPolicy.

Requires langgraph>=1.0.0. No API keys or network access required.
"""

from __future__ import annotations

import asyncio
from typing import TypedDict

from langgraph.cache.memory import InMemoryCache
from langgraph.graph import END, START, StateGraph
from langgraph.types import CachePolicy, RetryPolicy


class WorkState(TypedDict):
    """Minimal state shared across retry, cache, and timeout demos."""

    key: str
    result: str


def demo_transient_retry() -> None:
    """Verify RetryPolicy recovers when a transient error clears before max_attempts."""
    attempts = 0

    def flaky_node(state: WorkState) -> dict[str, str]:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise ConnectionError(f"transient failure #{attempts}")
        return {"result": f"{state['key']}:recovered on attempt {attempts}"}

    policy = RetryPolicy(
        initial_interval=0.01,
        backoff_factor=2.0,
        max_interval=0.05,
        max_attempts=3,
        jitter=False,
        retry_on=(ConnectionError,),
    )
    builder = StateGraph(WorkState)
    builder.add_node("flaky", flaky_node, retry_policy=policy)
    builder.add_edge(START, "flaky")
    builder.add_edge("flaky", END)
    graph = builder.compile()

    res = graph.invoke({"key": "job-1", "result": ""})
    print(f"Result: {res['result']} (attempts={attempts})")
    assert attempts == 3
    assert "recovered on attempt 3" in res["result"]


def demo_fail_fast_non_retryable() -> None:
    """Verify permanent exceptions NOT listed in retry_on fail on attempt 1."""
    attempts = 0

    def bad_input_node(state: WorkState) -> dict[str, str]:
        nonlocal attempts
        attempts += 1
        raise ValueError(f"invalid payload for {state['key']}")

    policy = RetryPolicy(
        initial_interval=0.01,
        max_attempts=4,
        jitter=False,
        retry_on=(ConnectionError, TimeoutError),
    )
    builder = StateGraph(WorkState)
    builder.add_node("validate", bad_input_node, retry_policy=policy)
    builder.add_edge(START, "validate")
    builder.add_edge("validate", END)
    graph = builder.compile()

    caught = False
    try:
        graph.invoke({"key": "bad", "result": ""})
    except ValueError:
        caught = True

    print(f"Caught ValueError after exactly {attempts} attempt (not retried)")
    assert caught and attempts == 1


def demo_cache_policy() -> None:
    """Verify CachePolicy skips re-executing a deterministic node on identical inputs."""
    compute_calls = 0

    def expensive_node(state: WorkState) -> dict[str, str]:
        nonlocal compute_calls
        compute_calls += 1
        return {"result": f"computed:{state['key']}"}

    builder = StateGraph(WorkState)
    builder.add_node("compute", expensive_node, cache_policy=CachePolicy(ttl=60))
    builder.add_edge(START, "compute")
    builder.add_edge("compute", END)
    graph = builder.compile(cache=InMemoryCache())

    r1 = graph.invoke({"key": "doc-42", "result": ""})
    calls_after_first = compute_calls
    r2 = graph.invoke({"key": "doc-42", "result": ""})
    print(f"Run 1 compute count: {calls_after_first} | Run 2 compute count: {compute_calls} (cache hit!)")
    assert r1["result"] == r2["result"] == "computed:doc-42"
    assert calls_after_first == 1
    assert compute_calls == 1


async def demo_async_timeout_with_retry() -> None:
    """Verify asyncio.wait_for timeout raises TimeoutError and RetryPolicy retries."""
    attempts = 0

    async def slow_then_fast(state: WorkState) -> dict[str, str]:
        nonlocal attempts
        attempts += 1

        async def _work() -> str:
            delay = 0.25 if attempts == 1 else 0.01
            await asyncio.sleep(delay)
            return f"ok:{state['key']}:attempt-{attempts}"

        # Per-attempt timeout bounds slow upstream hangs inside a superstep.
        value = await asyncio.wait_for(_work(), timeout=0.05)
        return {"result": value}

    policy = RetryPolicy(
        initial_interval=0.01,
        max_attempts=3,
        jitter=False,
        retry_on=(TimeoutError,),
    )
    builder = StateGraph(WorkState)
    builder.add_node("async_fetch", slow_then_fast, retry_policy=policy)
    builder.add_edge(START, "async_fetch")
    builder.add_edge("async_fetch", END)
    graph = builder.compile()

    res = await graph.ainvoke({"key": "stream-9", "result": ""})
    print(f"Async timeout recovered on attempt {attempts} (result={res['result']})")
    assert attempts == 2
    assert res["result"] == "ok:stream-9:attempt-2"


def main() -> None:
    """Run all retry, caching, and timeout demonstrations."""
    print("=== 1. RetryPolicy Transient Recovery ===")
    demo_transient_retry()

    print("\n=== 2. Selective retry_on Fail-Fast ===")
    demo_fail_fast_non_retryable()

    print("\n=== 3. CachePolicy + InMemoryCache ===")
    demo_cache_policy()

    print("\n=== 4. Async Timeout + RetryPolicy ===")
    asyncio.run(demo_async_timeout_with_retry())

    print("All retries and timeouts assertions passed.")


if __name__ == "__main__":
    main()
