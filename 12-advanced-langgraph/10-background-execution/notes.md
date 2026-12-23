# Notes — Background Execution

> Module: **12 — Advanced LangGraph** | Subtopic: **10 — Background Execution**

---

## 1. Introduction

Web frameworks and API gateways typically enforce request timeouts of 15–60 seconds. Yet real agentic workflows—scraping 20 sources, running multi-step code tests, generating compliance reports—regularly take minutes. **Background execution** decouples *job submission* from *job completion*: the caller submits work and immediately gets a `job_id`/`thread_id` handle, while the graph runs asynchronously in the background and persists progress to a checkpointer.

## 2. What Is the Concept

Background execution follows the **submit → track → retrieve (or cancel)** pattern:

- **Submit:** Enqueue or schedule `graph.ainvoke(...)` / `graph.astream(...)` with a dedicated `thread_id` and return a lightweight handle immediately (`202 Accepted` in REST APIs).
- **Track:** Clients either poll job status + `await graph.aget_state(config)` or subscribe to SSE/WebSocket progress events emitted via `stream_mode="custom"` / `"updates"`.
- **Retrieve:** Once complete, fetch the final output from the job registry or the final checkpoint snapshot.
- **Cancel:** Cooperatively cancel the running `asyncio.Task` (or queue task), catching `CancelledError` cleanly so completed checkpoints remain inspectable for debugging or later resume.

## 3. Why It Is Important

- **No Gateway Timeouts:** Long workflows finish reliably regardless of client disconnects or mobile network drops.
- **Responsive UX:** Users receive instant confirmation and live milestone updates instead of a frozen spinner.
- **Better Resource Governance:** Bounded worker pools/semaphores prevent sudden traffic spikes from exhausting memory or LLM rate limits.
- **Resumable Partial Progress:** Combined with durable checkpointers, even a cancelled or restarted background job retains completed steps.

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **Job Handle** | Lightweight identifier (`job_id`, `thread_id`) returned immediately upon submission. |
| **Lifecycle States** | `queued → running → completed \| failed \| cancelled`. |
| **`asyncio.create_task`** | In-process non-blocking coroutine scheduling (ideal for demos/single-worker prototypes). |
| **Distributed Worker Queue** | External broker (Redis/Postgres queue, Celery, Temporal, or LangGraph Server/Platform) surviving process restarts. |
| **Cooperative Cancellation** | Cancelling an async task at `await` boundaries via `task.cancel()`, handling `asyncio.CancelledError`. |
| **Backpressure** | Bounding concurrent active background jobs via `asyncio.Semaphore` or queue worker counts. |
| **Strong Task Reference** | Keeping live `asyncio.Task` objects in a dict/set so Python's garbage collector never destroys them mid-run. |

## 5. How It Works Internally

1. **In-Process Pattern (`asyncio.create_task`):**
   - `submit()` creates a unique `thread_id`, stores a `JobRecord(status="queued")`, spawns an `asyncio.Task` running `graph.astream(input, config=..., stream_mode="updates")`, and **saves a strong reference** to the task.
   - As each superstep finishes, the runner updates `record.progress` / `record.last_node` immediately.
   - If `cancel()` is called, `task.cancel()` injects `asyncio.CancelledError` at the next `await` point inside the async graph node or runtime; the runner marks `status="cancelled"` and keeps the latest checkpoint intact.
2. **Production Multi-Process Pattern:**
   - The HTTP API writes a job message to a durable broker (or LangGraph Server's background runs endpoint) and returns `202 Accepted`.
   - Separate worker processes consume jobs, execute `graph.ainvoke(..., durability="sync")` against a shared Postgres checkpointer, and publish progress events over Redis pub/sub or WebSockets.
   - Clients poll `/jobs/{id}` (reading the shared checkpointer) or reconnect to an SSE stream seamlessly.

## 6. Architecture & Execution Flow

```mermaid
flowchart TB
    CLIENT(["Client / API Caller"]) -- "POST /runs (non-blocking)" --> API["Job Manager / API"]
    API -- "202 Accepted {job_id, thread_id}" --> CLIENT
    API --> Q["Async Task / Bounded Queue"]
    Q --> W["Background Worker\ngraph.astream(..., config={thread_id})"]
    W --> CP[("Checkpointer\n(per-step snapshots)")]
    W --> STATUS[("Job Status Store\nqueued/running/completed/cancelled")]
    CLIENT -. "Poll status or Cancel" .-> API
    API -. "Read latest snapshot" .-> CP
    API -. "Read status" .-> STATUS
```

## 7. Important APIs, Classes, Methods & Parameters

- **`await graph.ainvoke(input, config=..., context=..., durability=...)`**: Async graph execution compatible with `asyncio` event loops.
- **`async for event in graph.astream(input, config=..., stream_mode="updates"|"custom")`**: Streams incremental progress from inside background tasks.
- **`await graph.aget_state(config)`**: Non-blocking snapshot inspection for status endpoints.
- **`asyncio.create_task(coro)` / `task.cancel()` / `asyncio.Semaphore(limit)`**: Python stdlib primitives for local background scheduling, cancellation, and backpressure.
- **`config={"configurable": {"thread_id": job_id}}`**: Strict state isolation between concurrent background runs.

## 8. Syntax & Code Explanations

```python
import asyncio
from dataclasses import dataclass, field

@dataclass
class JobRecord:
    job_id: str
    status: str = "queued"
    progress: list[str] = field(default_factory=list)
    result: dict | None = None
    error: str | None = None

async def _run_job(graph, record: JobRecord, payload: dict, sem: asyncio.Semaphore) -> None:
    config = {"configurable": {"thread_id": record.job_id}}
    async with sem:  # Backpressure: cap simultaneous background runs
        record.status = "running"
        try:
            async for update in graph.astream(payload, config=config, stream_mode="updates"):
                record.progress.extend(update.keys())
            snap = await graph.aget_state(config)
            record.result = dict(snap.values)
            record.status = "completed"
        except asyncio.CancelledError:
            record.status = "cancelled"
            raise  # Always re-raise CancelledError per asyncio contract
        except Exception as exc:
            record.status = "failed"
            record.error = str(exc)
```

- Always hold a strong reference to every `asyncio.Task` returned by `asyncio.create_task(...)` until completion.
- Always **re-raise `asyncio.CancelledError`** after updating job status so outer task supervisors shut down cleanly.

## 9. Step-by-Step Implementation

1. Build graph nodes as `async def` functions using non-blocking I/O (`await asyncio.sleep`, async HTTP/DB clients) so cancellation and concurrency work cleanly.
2. Assign a **unique `thread_id`** per background job (never reuse across unrelated users/jobs).
3. Wrap execution in a lightweight `BackgroundJobManager` tracking `JobRecord` state and strong task references.
4. Enforce **concurrency backpressure** with `asyncio.Semaphore(max_parallel_jobs)` (or bounded worker pool count).
5. Stream step updates with `graph.astream(..., stream_mode="updates")` so callers see real-time progress rather than waiting blindly for completion.
6. Handle `asyncio.CancelledError` cleanly, preserving the latest checkpointed state for diagnostics or later resume.
7. For multi-server production deployments, move task dispatch from in-memory `asyncio.create_task` to a persistent queue (or LangGraph Server background runs) backed by Postgres.

## 10. Practical Examples

See the complete offline runnable script at [`code/01_background_execution.py`](./code/01_background_execution.py), which demonstrates:

1. A non-blocking **`BackgroundJobManager`** submitting multiple async LangGraph runs concurrently with unique `thread_id`s.
2. Real-time **progress polling** via `stream_mode="updates"` and `aget_state`.
3. **Backpressure** using `asyncio.Semaphore(2)`.
4. **Cooperative cancellation** stopping a slow background job cleanly while preserving completed jobs untouched.

## 11. Expected Output

> **Note:** Output below is **illustrative** (`langgraph` is not preinstalled in this audit environment).

```text
=== Background Execution Demo ===
Submitted jobs: ['job-1', 'job-2', 'job-cancel'] (returned immediately!)
Cancelled 'job-cancel' -> status=cancelled | progress=['step_1']
Completed 'job-1' -> status=completed | steps=['step_1', 'step_2', 'step_3']
Completed 'job-2' -> status=completed | steps=['step_1', 'step_2', 'step_3']
All background execution assertions passed.
```

## 12. Real-World Applications

- **Deep Research & Report Generation:** Users submit a research brief, close the browser tab, and receive a notification once the multi-minute graph completes.
- **Batch Compliance / Document Audits:** Queue hundreds of independent documents processed concurrently by bounded workers.
- **Async Human-in-the-Loop Tickets:** Run preparation steps in the background, pause at an approval `interrupt()`, and wake back up hours later on webhook callback.
- **CI/CD Code Review Agents:** Trigger background PR analysis from a GitHub webhook (`202 Accepted`) without blocking webhook delivery.

## 13. Advantages & Limitations

**Advantages**
- Eliminates HTTP/gateway timeouts for slow agentic pipelines.
- Gives users immediate feedback and real-time step progress.
- Easy to layer clean cancellation and concurrency limits.

**Limitations**
- In-process `asyncio.create_task` jobs are **lost if the web server restarts**—production requires a durable external queue/worker pool + persistent checkpointer.
- Sync blocking I/O inside an `async def` node freezes the event loop, breaking polling and cancellation.
- Swallowing `CancelledError` or ignoring strong task references causes subtle hangs or disappeared jobs.

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Calling `asyncio.create_task(...)` without storing a reference | Task sporadically garbage-collected mid-run | Store tasks in `self._tasks[job_id]` and remove them in a `finally` block. |
| Calling blocking `time.sleep()` or sync `requests.get()` inside `async def` node | Event loop stalls; status polling hangs and cancel fails | Use `await asyncio.sleep()` and async clients (or offload via `asyncio.to_thread`). |
| Sharing one `thread_id` across two concurrent background jobs | Interleaved state corruption and checkpoint collisions | Generate a fresh UUID/ID per job (`thread_id=job_id`). |
| Relying on in-process memory registry across multiple pods/workers | `GET /jobs/{id}` returns 404 when load balancer hits another pod | Store job status + checkpoints in shared Postgres/Redis. |
| Catching `Exception` and forgetting `CancelledError` cleanup | Cancelled jobs get stuck in `"running"` forever | Explicitly catch `asyncio.CancelledError`, set `status="cancelled"`, and `raise`. |

## 15. Best Practices

- **Return immediately with `job_id` + `thread_id`** and stream or poll progress separately.
- **Use async-native nodes and checkpointers** for responsive cancellation and high throughput.
- **Bound active runs** via `asyncio.Semaphore` (local) or worker pool size (distributed).
- **Store durable job metadata + checkpoints externally** (Postgres/Redis) in production so restarts never orphan jobs.
- **Shut down gracefully on `SIGTERM`**: cancel pending tasks and let active checkpoints flush.

## 16. Comparison with Related Concepts

| Pattern | Blocks Caller? | Survives Server Restart? | Best For |
| :--- | :---: | :---: | :--- |
| Foreground `invoke()` | Yes | No | Sub-second interactive calls |
| In-process `asyncio.create_task` | No | No (needs durable queue) | Prototypes, single-process tools, local UIs |
| Durable queue + worker pool | No | **Yes** (with Postgres saver) | Production multi-minute agents |
| LangGraph Platform background runs | No | **Yes** (managed) | Turnkey production deployment |

## 17. Key Takeaways

1. Background execution decouples submission (`job_id` / `thread_id`) from long-running completion.
2. Always keep **strong references** to `asyncio.Task` objects and **re-raise `CancelledError`**.
3. Give every background job a **unique `thread_id`** for complete checkpoint isolation.
4. Bound concurrent runs with a **semaphore / worker pool** to protect downstream services.
5. For restart-safe production systems, pair a **persistent queue** with a **persistent checkpointer**.

## 18. Interview Questions & Answers

1. **Q: Why can't you rely solely on `asyncio.create_task(graph.ainvoke(...))` for mission-critical production background jobs?**
   **A:** In-process tasks live in a single server's RAM. If that container crashes, scales down, or redeploys mid-run, the task disappears and no other pod can see its status. Production requires a persistent queue/worker architecture plus a shared checkpointer (like Postgres).

2. **Q: What happens if you call `asyncio.create_task(coro)` and discard the returned task object?**
   **A:** Python's `asyncio` docs explicitly warn that the event loop only holds a weak reference to tasks, so a discarded task may be garbage-collected mid-execution before finishing. Always keep a strong reference until completion.

3. **Q: Why must `async def` nodes avoid synchronous blocking calls like `time.sleep()` or `requests.get()`?**
   **A:** Blocking the single event loop thread freezes *every* concurrent background job, breaks status polling endpoints, and prevents `task.cancel()` from taking effect until the blocking call returns.

4. **Q: How should a background job runner handle `asyncio.CancelledError`?**
   **A:** Catch it explicitly, record `status = "cancelled"` (plus optional cleanup), keep the last saved checkpoint intact for debugging or resume, and **re-raise** `CancelledError` so structured concurrency and shutdown logic work properly.

5. **Q: How does `thread_id` isolation relate to background execution?**
   **A:** Because a checkpointer keys history and state snapshots by `thread_id`, running two background jobs concurrently on the same `thread_id` corrupts both runs' checkpoints. Every independent job needs a unique `thread_id`.

## 19. Official Documentation & References

- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution)
- [Streaming](https://docs.langchain.com/oss/python/langgraph/streaming)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
