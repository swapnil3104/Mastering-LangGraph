# Notes — Retries and Timeouts

> Module: **12 — Advanced LangGraph** | Subtopic: **08 — Retries and Timeouts**

---

## 1. Introduction

Calling external APIs without retry and timeout bounds creates the two worst failure modes in production: **flaky failures** (dropping valid requests over a 100ms network blip) and **infinite hangs** (one stalled upstream holding worker threads and blocking an entire Pregel superstep barrier). LangGraph `>=1.0.0` provides native **`RetryPolicy`** and **`CachePolicy`** declarations right on `add_node(...)`, which pair cleanly with explicit Python timeout guards.

## 2. What Is the Concept

- **`RetryPolicy`**: Declarative per-node policy telling the Pregel runtime to re-invoke a failed node up to `max_attempts` with exponential backoff (`initial_interval * backoff_factor ** attempt`, capped at `max_interval`) plus optional random `jitter`, triggered only when `retry_on` matches the raised exception.
- **Timeout Guard**: An upper bound on how long a single attempt (or entire node) may run before aborting with `TimeoutError`—especially vital inside Pregel because parallel superstep barriers wait for the slowest task!
- **`CachePolicy`**: Declarative per-node memoization caching node outputs by input key for `ttl` seconds (backed by a compiled `cache=InMemoryCache()` or persistent cache), eliminating redundant work on replays or repeated identical inputs.

## 3. Why It Is Important

- **No Manual Retry Loops:** Keeps node functions clean and focused on business logic instead of duplicating `for attempt in range(...)` boilerplate everywhere.
- **Thundering-Herd Protection:** Exponential backoff + jitter spreads retry storms across time instead of slamming a recovering API all at once.
- **Fail-Fast Precision:** Restricting `retry_on` avoids wasting time retrying deterministic bugs (`ValueError`, `KeyError`, HTTP 400).
- **Predictable Tail Latency:** Timeouts prevent one hung socket from stalling an entire parallel fan-out superstep.

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`RetryPolicy`** | `langgraph.types.RetryPolicy` specifying backoff, max attempts, jitter, and retryable error filter. |
| **`retry_on`** | Exception class, tuple of exception classes, or predicate `Callable[[Exception], bool]` controlling whether to retry. |
| **Exponential Backoff** | Delay grows multiplicatively each retry: `min(max_interval, initial_interval * backoff_factor**(n-1))`. |
| **Jitter** | Random perturbation added to backoff delay so concurrent retries desynchronize. |
| **`CachePolicy`** | `langgraph.types.CachePolicy(key_func=..., ttl=...)` enabling per-node result caching. |
| **`InMemoryCache`** | `langgraph.cache.memory.InMemoryCache` passed via `builder.compile(cache=...)`. |
| **Per-Attempt vs. Total Timeout** | Per-attempt limits each individual try; total budget caps `max_attempts * attempt_timeout + backoffs`. |

## 5. How It Works Internally

1. When Pregel executes a task whose node has a `RetryPolicy`, it wraps the invocation in a retry loop *inside the task runner* before emitting writes to the superstep barrier.
2. If the node raises an exception:
   - LangGraph evaluates `retry_on(exc)` (default skips common non-retryable programming errors like `ValueError`, `TypeError`, `KeyError`, `SyntaxError`, `LookupError`, `AttributeError`, `NameError`, `RuntimeError`? — always specify `retry_on=(...)` explicitly for predictable behavior!).
   - If retryable and `attempt < max_attempts`, the runner sleeps for the computed backoff interval (with jitter if enabled) and invokes the node again with the **same immutable state snapshot**.
   - If not retryable or `attempt == max_attempts`, the exception propagates out of the task and aborts the superstep.
3. For **`CachePolicy`**, Pregel computes the cache key before running the node; on a cache hit (within `ttl`), it skips execution entirely and emits the cached write straight to the barrier.

> **Idempotency Warning:** Retried nodes re-run from the top! Non-idempotent side effects (charging a card, sending an email) must either be idempotent via an idempotency key or isolated inside a durable `@task` / separate node.

## 6. Architecture & Execution Flow

```mermaid
flowchart TB
    CALL(["Task Scheduled for Node"]) --> CACHE{"CachePolicy Hit\nwithin TTL?"}
    CACHE -- Yes --> RETURN(["Emit Cached Write"])
    CACHE -- No --> TRY["Execute Node Attempt\n(wrapped in timeout guard)"]
    TRY -- "Success" --> STORE["Store in Cache (if enabled)"]
    STORE --> RETURN
    TRY -- "Exception / TimeoutError" --> CHECK{"Matches retry_on AND\nattempt < max_attempts?"}
    CHECK -- Yes --> BACKOFF["Sleep exponential backoff\n+ optional jitter"]
    BACKOFF --> TRY
    CHECK -- No --> FAIL(["Propagate Error to Superstep"])
```

## 7. Important APIs, Classes, Methods & Parameters

- **`from langgraph.types import RetryPolicy`**:
  - `initial_interval: float = 0.5` — seconds before first retry.
  - `backoff_factor: float = 2.0` — multiplier applied per subsequent retry.
  - `max_interval: float = 128.0` — maximum sleep interval cap (seconds).
  - `max_attempts: int = 3` — **total** attempts including the initial try (`3` = 1 try + 2 retries).
  - `jitter: bool = True` — randomize sleep slightly to prevent synchronized bursts.
  - `retry_on: type[Exception] | Sequence[type[Exception]] | Callable[[Exception], bool]` — decides which exceptions trigger retry.
- **`from langgraph.types import CachePolicy`**:
  - `key_func: Callable[..., str | bytes]` — computes cache key from node inputs.
  - `ttl: int | None` — time-to-live in seconds (`None` = no expiry).
- **`from langgraph.cache.memory import InMemoryCache`**: Passed to `builder.compile(cache=InMemoryCache())`.
- **`builder.add_node("name", fn, retry_policy=RetryPolicy(...), cache_policy=CachePolicy(...))`**.
- **Timeouts (standard library):** `await asyncio.wait_for(coro, timeout=seconds)` for async nodes; `concurrent.futures.ThreadPoolExecutor` / HTTP client `timeout=` for sync calls.

## 8. Syntax & Code Explanations

```python
import asyncio
from typing import TypedDict
from langgraph.cache.memory import InMemoryCache
from langgraph.graph import StateGraph, START, END
from langgraph.types import CachePolicy, RetryPolicy

class FetchState(TypedDict):
    url: str
    data: str

def fetch_node(state: FetchState) -> dict[str, str]:
    return {"data": f"payload:{state['url']}"}

retry = RetryPolicy(
    initial_interval=0.05,
    backoff_factor=2.0,
    max_interval=1.0,
    max_attempts=3,
    jitter=False,
    retry_on=(ConnectionError, TimeoutError),
)

cache = CachePolicy(ttl=60)

builder = StateGraph(FetchState)
builder.add_node("fetch", fetch_node, retry_policy=retry, cache_policy=cache)
builder.add_edge(START, "fetch")
builder.add_edge("fetch", END)
graph = builder.compile(cache=InMemoryCache())
```

- `max_attempts=3` means **at most 3 total calls** (1 initial + 2 retries), *not* 1 + 3 = 4.
- Pairing `TimeoutError` inside `retry_on` lets transient hangs retry automatically with backoff—always ensure total worst-case time fits inside your caller's SLA!

## 9. Step-by-Step Implementation

1. Define narrow retryable exception tuples (`(ConnectionError, TimeoutError, RateLimitError)`) or a predicate checking HTTP status codes (`429`, `502`, `503`, `504`).
2. Attach `retry_policy=RetryPolicy(...)` via `builder.add_node(...)` on external I/O nodes only.
3. Wrap blocking/async calls with explicit timeouts (`timeout=` on HTTP/LLM SDK clients + `asyncio.wait_for` for async orchestration).
4. Compute your **worst-case wall-clock budget**: `total_max <= sum(attempt_timeout + backoff_i)`.
5. Add `cache_policy=CachePolicy(ttl=...)` and `compile(cache=InMemoryCache())` on expensive, pure/deterministic nodes.
6. Test all four behaviors offline: transient recovery, non-retryable fail-fast, cache hit skipping recomputation, and timeout triggering retry/abort.

## 10. Practical Examples

See the complete offline runnable script at [`code/01_retries_and_timeouts.py`](./code/01_retries_and_timeouts.py), which demonstrates:

1. **`RetryPolicy`** recovering transparently from two `ConnectionError` blips on attempt 3.
2. **Fail-fast behavior** verifying a non-retryable `ValueError` aborts immediately on attempt 1.
3. **`CachePolicy` + `InMemoryCache`** skipping re-execution across identical repeated calls.
4. **Async timeout guard** (`asyncio.wait_for`) raising `TimeoutError` and retrying via `RetryPolicy` on an async node.

## 11. Expected Output

> **Note:** Output below is **illustrative** (`langgraph` is not preinstalled in this audit environment).

```text
=== 1. RetryPolicy Transient Recovery ===
Result: recovered on attempt 3 (attempts=3)

=== 2. Selective retry_on Fail-Fast ===
Caught ValueError after exactly 1 attempt (not retried)

=== 3. CachePolicy + InMemoryCache ===
Run 1 compute count: 1 | Run 2 compute count: 1 (cache hit!)

=== 4. Async Timeout + RetryPolicy ===
Async timeout recovered on attempt 2 (attempts=2)
All retries and timeouts assertions passed.
```

## 12. Real-World Applications

- **LLM API Rate Limits (429 / 503):** Back off exponentially with jitter while failing fast on 400 invalid prompt errors.
- **External Tool Hardening:** Cap slow SQL/web-scraping calls with per-node timeouts so one bad query can't stall parallel fan-out branches.
- **Expensive Deterministic Preprocessing:** Attach `CachePolicy` to document chunking or embedding lookup nodes during replay and testing.
- **Multi-Step Pipelines:** Combine `RetryPolicy` at the node level with durable checkpoints so crashed runs resume right where they left off.

## 13. Advantages & Limitations

**Advantages**
- Declarative, minimal boilerplate right in `add_node(...)`.
- Consistent jittered exponential backoff across sync and async nodes.
- Clean separation between retry policy, caching, and business logic.

**Limitations**
- LangGraph nodes do not take a built-in `timeout=` kwarg directly on `add_node`; timeouts must be applied via SDK options, `asyncio.wait_for`, or executors.
- `RetryPolicy` retries the **entire node**—if a node makes 3 API calls and call #3 fails, calls #1 and #2 re-execute unless split into separate nodes/`@task`s.
- Naive retry + timeout multiplication (`5 retries × 60s timeout`) can cause surprisingly long hangs.

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Assuming `max_attempts=3` means 4 total calls | Gives up 1 try earlier than expected | Remember `max_attempts` includes the **initial** attempt. |
| Retrying non-idempotent side effects | Double charges or duplicate emails after timeout | Guard side effects with idempotency keys or isolate into distinct nodes. |
| Passing `cache_policy=` without `compile(cache=...)` | Caching silently inactive | Always pass a cache instance (`InMemoryCache()`) to `builder.compile(cache=...)`. |
| Using `retry=` instead of `retry_policy=` | Deprecation/confusion in `>=1.0.0` | Use `retry_policy=RetryPolicy(...)` and `cache_policy=CachePolicy(...)`. |
| Ignoring cumulative retry budget | Caller HTTP gateway times out before retries finish | Ensure `sum(timeouts + backoffs) < upstream SLA timeout`. |

## 15. Best Practices

- **Always specify `retry_on` explicitly** for predictable behavior across library upgrades.
- **Keep `jitter=True`** in production to prevent synchronized retry storms.
- **Keep nodes small and single-purpose** so retries re-run minimal work.
- **Always configure client-level timeouts** on HTTP/LLM clients *plus* `asyncio.wait_for` on async coroutines.
- **Make `max_interval` realistic** (e.g., 10–30s for interactive UX, higher for batch jobs).

## 16. Comparison with Related Concepts

| Feature | Purpose | Re-runs Node? | Needs Backend? |
| :--- | :--- | :---: | :---: |
| **`RetryPolicy`** | Survive transient exceptions | Yes (up to `max_attempts`) | No |
| **Timeout Guard** | Bound hung calls | Triggers `TimeoutError` (optionally retried) | No |
| **`CachePolicy`** | Skip duplicate pure work | No (returns cached output) | Yes (`InMemoryCache`/persistent cache) |
| **Fallback (`Command`)** | Degrade after permanent failure | Routes to different node | No |

## 17. Key Takeaways

1. Attach **`RetryPolicy`** directly on `add_node(..., retry_policy=...)` for transient failures only.
2. `max_attempts` counts the **initial attempt plus retries**.
3. Pair exponential backoff with **`jitter=True`** and explicit **`retry_on`** filters.
4. Bound every I/O call with explicit **timeouts** (`asyncio.wait_for` / client `timeout=`) and budget cumulative wall-clock time.
5. Add **`CachePolicy`** with `compile(cache=InMemoryCache())` to eliminate duplicate deterministic work.

## 18. Interview Questions & Answers

1. **Q: Why should `jitter=True` almost always stay enabled in production `RetryPolicy`?**
   **A:** When an upstream service blips and fails 500 concurrent requests together, fixed backoff causes all 500 clients to retry at the exact same millisecond (thundering herd). Jitter spreads retries smoothly over time so the service can recover.

2. **Q: What happens if a node fails on attempt 1 with `ValueError` when `retry_on=(ConnectionError, TimeoutError)`?**
   **A:** `RetryPolicy` sees `ValueError` does not match `retry_on`, skips sleeping/retrying, and immediately propagates `ValueError` on attempt 1.

3. **Q: If a node executes two LLM calls sequentially and call #2 hits HTTP 503, what does `RetryPolicy` do?**
   **A:** It re-runs the *entire* node from line 1, repeating call #1 and paying for it twice. Split expensive steps into separate nodes or durable `@task` functions to cache/checkpoint call #1 independently.

4. **Q: How does `CachePolicy` behave if you forget to pass `cache=` to `builder.compile()`?**
   **A:** Without a cache backend attached at compile time, there is nowhere to store or read cached results, so you must provide `compile(cache=InMemoryCache())` (or a persistent cache implementation) to activate `CachePolicy`.

5. **Q: Why is `sum(attempt_timeout + backoff)` critical to calculate?**
   **A:** A seemingly modest `max_attempts=5` with a 30s timeout and exponential backoff can silently stall a superstep (and upstream HTTP caller) for over 3 minutes.

## 19. Official Documentation & References

- [Use Graph API — Retry & Cache Policies](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
