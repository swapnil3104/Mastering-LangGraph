# Notes — Concurrency

> Module: **12 — Advanced LangGraph** | Subtopic: **12 — Concurrency**

---

## 1. Introduction

Agentic workflows are overwhelmingly **I/O-bound**: calling LLMs, querying vector databases, fetching web pages, and hitting microservices. Executing 10 independent lookups sequentially turns a 1-second wait into a 10-second crawl. LangGraph's Pregel engine runs parallel nodes and `Send` workers concurrently out of the box—but production engineers must also **bound**, **synchronize**, and **isolate** that concurrency so rate limits, connection pools, and shared state never break.

## 2. What Is the Concept

Concurrency in LangGraph operates at **two levels**:

1. **Intra-Run Parallelism (Same `thread_id`, Same Superstep):** Multiple sibling edges (fan-out) or `list[Send]` workers execute concurrently against the same frozen state snapshot and merge safely at the superstep barrier. Controlled via **`config["max_concurrency"]`**.
2. **Inter-Run Parallelism (Different `thread_id`s):** Hundreds of independent user requests run concurrently through the same compiled graph singleton, isolated by distinct `thread_id`s in the checkpointer.

## 3. Why It Is Important

- **Dramatically Lower Latency:** Parallelizing `N` independent tool/retrieval calls reduces latency from `sum(latencies)` toward `max(latencies)` (subject to `max_concurrency`).
- **Rate-Limit & Pool Protection:** Unbounded `Send` fan-out across 200 items fires 200 simultaneous LLM calls and triggers cascading HTTP 429s. Setting `max_concurrency` smooths bursts automatically.
- **Race-Free State Updates:** Superstep snapshots + reducers eliminate classic lock/mutex bugs on shared graph state.
- **Clean Scalability:** Async-native graphs handle hundreds of concurrent I/O-bound sessions on minimal CPU/RAM.

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`max_concurrency`** | `RunnableConfig` key capping how many tasks run simultaneously inside a superstep (or nested runnable). |
| **Intra-Superstep Parallelism** | Concurrent execution of sibling nodes / `Send` workers scheduled in the same Pregel step. |
| **Thread Pool (Sync) vs. Event Loop (Async)** | `invoke()` executes parallel nodes on worker threads; `ainvoke()` executes them as concurrent `asyncio` tasks. |
| **Frozen Snapshot** | Immutable state view shared by all tasks in a superstep—prevents torn reads. |
| **Barrier Merge** | Atomic commit at the end of a superstep applying all writes through channel reducers. |
| **Straggler Effect** | The barrier waits for the slowest task in a batch before starting the next superstep. |
| **Shared State Isolation** | Giving every concurrent invocation its own `thread_id` and keeping mutable state out of globals or `context`. |

## 5. How It Works Internally

1. **Planning:** In a single superstep, Pregel collects all triggered nodes or `Send` tasks (say, 6 worker tasks).
2. **Throttled Execution:**
   - For **sync** (`invoke`/`stream`), Pregel submits tasks to a `ThreadPoolExecutor` bounded by `max_concurrency`.
   - For **async** (`ainvoke`/`astream`), Pregel wraps concurrent coroutines with a semaphore matching `max_concurrency` so at most `N` tasks execute simultaneously.
3. **Barrier Commit:** Only after all 6 tasks complete does the engine reduce their outputs into the next state snapshot (deterministically, independent of which task finished first).
4. **Overlapping Runs:** Because the compiled graph itself holds topology rather than per-user state, multiple requests with different `thread_id`s share one compiled object safely—*as long as* node functions avoid mutating global variables or non-frozen `context` objects.

## 6. Architecture & Execution Flow

```mermaid
flowchart TB
    FAN["dispatch_items\nreturns 6 Send('worker', item_i)"]
    FAN --> GATE["Pregel Concurrency Gate\nmax_concurrency = 2"]
    subgraph WAVE["Superstep Execution (max 2 active at once)"]
        W1["worker(0) & worker(1)"]
        W2["worker(2) & worker(3)"]
        W3["worker(4) & worker(5)"]
        W1 --> W2 --> W3
    end
    GATE --> WAVE
    WAVE --> BARRIER["Barrier Merge\noperator.add reducer collects all 6 results"]
    BARRIER --> AGG["aggregate_node"]
```

## 7. Important APIs, Classes, Methods & Parameters

- **`config={"max_concurrency": N, "configurable": {"thread_id": "..."}}`**:
  - Caps parallel node / `Send` task concurrency in both sync (`invoke`) and async (`ainvoke`) runs.
  - `None` (default) imposes no explicit cap (beyond thread pool defaults in sync mode).
- **`Send(node, arg)`**: Spawns dynamic parallel tasks automatically governed by `max_concurrency`.
- **`await graph.ainvoke(...)` / `async for ... in graph.astream(...)`**: Async execution ideal for high-concurrency I/O-bound workloads.
- **`asyncio.gather(...)`**: Runs multiple *independent* graph invocations concurrently (each with a unique `thread_id`).
- **`Annotated[list[T], reducer]`**: Required on any key updated by multiple concurrent tasks in the same superstep.

## 8. Syntax & Code Explanations

```python
import asyncio
import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import Send

class BatchState(TypedDict):
    items: list[str]
    results: Annotated[list[str], operator.add]

class ItemPayload(TypedDict):
    item: str

def fan_out(state: BatchState) -> list[Send]:
    return [Send("worker", {"item": item}) for item in state["items"]]

async def worker(payload: ItemPayload) -> dict[str, list[str]]:
    await asyncio.sleep(0.05)  # Non-blocking async I/O
    return {"results": [f"done:{payload['item']}"]}

# Bound parallel Send tasks cleanly with max_concurrency=2
result = await graph.ainvoke(
    {"items": ["a", "b", "c", "d", "e", "f"], "results": []},
    config={"max_concurrency": 2},
)
```

- With 6 items and `max_concurrency=2`, Pregel runs at most 2 workers simultaneously—finishing in ~3 waves (~0.15s) instead of firing all 6 at once (0.05s, risking 429s) or sequentially (0.30s).

## 9. Step-by-Step Implementation

1. Write I/O-bound nodes as `async def` functions using non-blocking async clients.
2. Add reducers (`Annotated[T, reducer]`) to every shared key written by parallel branches or `Send` workers.
3. Keep node functions free of shared mutable globals and freeze `context_schema` dataclasses (`frozen=True`).
4. Pass `config={"max_concurrency": N}` tuned to your LLM/DB rate limits and connection pool size.
5. Assign a unique `thread_id` to every concurrent user run (`asyncio.gather` across threads).
6. Instrument tests with an atomic active-counter to prove peak in-flight concurrency never exceeds `max_concurrency`.

## 10. Practical Examples

See the complete offline runnable script at [`code/01_concurrency.py`](./code/01_concurrency.py), which demonstrates:

1. Dynamic `Send` fan-out across 6 async workers throttled with **`max_concurrency=2`**, tracking and asserting **`peak_active <= 2`** (and `peak_active == 2` proving real parallelism).
2. Race-free barrier aggregation using `operator.add`.
3. Concurrent execution of **3 independent graph runs** via `asyncio.gather` using isolated `thread_id`s on the same compiled graph singleton.

## 11. Expected Output

> **Note:** Output below is **illustrative** (`langgraph` is not preinstalled in this audit environment).

```text
=== 1. Throttled Send Fan-Out (6 items, max_concurrency=2) ===
Processed: 6 items | peak_active=2 (limit=2)

=== 2. Concurrent Independent Threads (asyncio.gather) ===
Thread outputs: ['t-1:ok', 't-2:ok', 't-3:ok']
All concurrency assertions passed.
```

## 12. Real-World Applications

- **High-Volume RAG Pipelines:** Query vector search, keyword search, and graph DB concurrently per request, capping total DB connections across requests.
- **Rate-Limited Batch Enrichment:** Fan out 500 customer records via `Send` with `max_concurrency=5` to match an API provider's RPM/concurrency quota.
- **Multi-User SaaS Serving:** Share one compiled graph singleton across thousands of concurrent async requests safely with unique `thread_id`s.
- **Ensemble Evaluation / Map-Reduce:** Run multiple scoring rubrics concurrently and aggregate scores cleanly via reducers.

## 13. Advantages & Limitations

**Advantages**
- Built-in declarative parallelism without manual `ThreadPoolExecutor` / `asyncio.gather` boilerplate inside nodes.
- Single `max_concurrency` knob protects downstream APIs and databases.
- Snapshot isolation prevents torn reads and intra-step data races.

**Limitations**
- Every superstep barrier waits for the **slowest** item in the fan-out (straggler effect).
- `max_concurrency` applies per invocation—multi-tenant global rate limiting across *different* runs still needs an external token bucket or shared semaphore.
- Blocking sync I/O inside `async def` nodes collapses all concurrency back down to 1.

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Running 100 `Send` tasks with no `max_concurrency` | HTTP 429 storms or DB pool exhaustion | Set `config={"max_concurrency": N}` sized to downstream quotas. |
| Two concurrent nodes updating a plain `str`/`dict` key | `InvalidUpdateError` | Attach a reducer (`Annotated[T, reducer]`) or write to separate keys. |
| Sharing a `thread_id` between overlapping requests | Corrupted interleaved checkpoints | Generate a unique `thread_id` per independent session/job. |
| Using `time.sleep()` or sync SDK inside `async def` node | Zero real concurrency; event loop stalls | Use `await asyncio.sleep()` / async SDKs (or sync `def` nodes for thread-pool execution). |
| Mutating a module-level list/dict inside parallel nodes | Race conditions and cross-user data leaks | Return partial state dicts only; keep context immutable. |

## 15. Best Practices

- **Prefer `async def` nodes** with async clients for I/O-bound workloads.
- **Always set `max_concurrency`** when fan-out width is user- or data-driven (`Send`).
- **Pair `max_concurrency` with `RetryPolicy`** and per-task timeouts so one slow item doesn't stall the wave.
- **Use a global limiter** (Redis token bucket or shared `asyncio.Semaphore` in `runtime.context`) when enforcing org-wide LLM quotas across concurrent users.
- **Keep compiled graphs stateless** and pass unique `thread_id`s per concurrent run.

## 16. Comparison with Related Concepts

| Approach | Scope | Bounds Parallelism? | Integrates with Checkpointing? |
| :--- | :--- | :---: | :---: |
| `max_concurrency` in `RunnableConfig` | Single graph run / superstep | **Yes** | **Yes** |
| Shared `asyncio.Semaphore` in `context` | All runs in one process | **Yes** | Yes |
| External rate limiter (Redis) | Cluster-wide across pods | **Yes** | Yes |
| Manual `asyncio.gather` inside 1 node | Inside a single node only | Manual | No (loses per-task retries/history) |

## 17. Key Takeaways

1. Pregel executes sibling nodes and `Send` workers **concurrently within a superstep** against an immutable snapshot.
2. Bound dynamic fan-out using **`config={"max_concurrency": N}`** to avoid 429s and pool exhaustion.
3. Combine concurrent writes safely using **reducers**—never plain `LastValue` keys.
4. Keep compiled graphs stateless and isolate concurrent runs with **unique `thread_id`s**.
5. For cluster-wide quotas across users, pair `max_concurrency` with a shared limiter.

## 18. Interview Questions & Answers

1. **Q: How does `config={"max_concurrency": 2}` behave when a node dispatches 6 `Send` tasks?**
   **A:** All 6 tasks belong to the same superstep, but Pregel executes at most 2 simultaneously. As each finishes, another starts until all 6 finish, and only then does the barrier merge all 6 outputs at once.

2. **Q: Does `max_concurrency` limit total concurrency across 50 simultaneous users calling `graph.ainvoke()`?**
   **A:** No—`max_concurrency` in `RunnableConfig` bounds concurrency *within that invocation*. To enforce a global cap across users, inject a shared `asyncio.Semaphore` (single-process) or distributed rate limiter (multi-process) via `runtime.context`.

3. **Q: What is the difference between sync `invoke()` and async `ainvoke()` parallelism in LangGraph?**
   **A:** Sync `invoke()` schedules parallel tasks onto a thread pool (good for blocking sync I/O, higher per-task memory overhead). Async `ainvoke()` runs them on the `asyncio` event loop (ideal for high-concurrency non-blocking I/O).

4. **Q: Why can two parallel nodes never cause a dirty read of each other's state updates?**
   **A:** Every task in a superstep receives the same frozen snapshot committed at the previous barrier; writes are applied atomically only after the superstep completes.

5. **Q: Why should you prefer `Send` + `max_concurrency` over a manual `asyncio.gather()` inside one giant node?**
   **A:** With `Send`, each worker gets independent LangGraph task visibility—meaning individual `RetryPolicy`, `CachePolicy`, streaming events, debug traces, and checkpointing work per item rather than treating the whole batch as one opaque black box.

## 19. Official Documentation & References

- [Use Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Streaming](https://docs.langchain.com/oss/python/langgraph/streaming)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
