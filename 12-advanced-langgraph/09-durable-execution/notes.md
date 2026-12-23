# Notes — Durable Execution

> Module: **12 — Advanced LangGraph** | Subtopic: **09 — Durable Execution**

---

## 1. Introduction

Ordinary Python scripts lose all in-memory state if a container restarts, a network call fails midway, or a workflow waits 48 hours for human approval. **Durable execution** persists workflow progress at every step boundary so execution can pause, crash, restart on a completely different worker, and resume exactly where it left off—*without* duplicating completed API calls, charges, or LLM invocations.

## 2. What Is the Concept

LangGraph delivers durable execution through three building blocks:

1. **Checkpointer:** Persists step snapshots and task writes keyed by `thread_id` (e.g., `InMemorySaver` for local tests, Postgres/Redis savers in production).
2. **`durability` Mode (`langgraph>=1.0.0`):** Controls *when* checkpoints are flushed:
   - **`"sync"`:** Persist **synchronously** before starting the next step (highest durability; guarantees zero lost completed steps on crash).
   - **`"async"`:** Persist **asynchronously** in the background while the next step begins (good balance of speed and safety; small crash window before flush).
   - **`"exit"`:** Persist **only** when the graph exits, pauses on interrupt, or errors (lowest overhead; intermediate steps are lost if the process is hard-killed mid-run).
3. **Replay-Safe Task Boundaries (`@task` or Separate Graph Nodes):** Non-deterministic calls (LLM requests, API calls, `uuid4()`, timestamps) live inside `@task` functions (Functional API) or graph nodes (Graph API). On resume, completed tasks return their **saved checkpointed results** instead of executing again.

## 3. Why It Is Important

- **Crash Recovery Without Duplicate Work:** Re-running a crashed 10-step agent skips steps 1–6 and picks up directly at step 7.
- **Side-Effect Safety:** Prevents double-charging a card or sending two Slack messages when resuming after a downstream failure.
- **Multi-Day Human-in-the-Loop:** Wait hours/days at an `interrupt()` using zero compute while the checkpointer preserves full state.
- **Tunable Performance:** Choose `"exit"` for fast short-lived chats, `"async"` for balanced throughput, or `"sync"` for financial/compliance flows.

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`durability`** | Execution parameter (`"sync" \| "async" \| "exit"`) passed to `invoke`/`stream`/`ainvoke`/`astream`. |
| **`@entrypoint(checkpointer=...)`** | Functional API decorator turning a Python function into a durable, checkpointed workflow. |
| **`@task`** | Functional API decorator marking a side-effectful or non-deterministic step whose result is memoized by the checkpointer. |
| **Replay Determinism** | Requirement that code *outside* `@task` behaves deterministically on resume so task call order matches saved writes. |
| **Idempotency Key** | Unique request identifier sent to external APIs so even a mid-call crash retry executes the effect at most once. |
| **`Command(resume=...)`** | Payload resuming a workflow paused at `interrupt(...)`. |
| **`invoke(None, config)`** | Resumes a graph from its latest saved checkpoint after a crash/failure. |

## 5. How It Works Internally

1. **Before resuming a `thread_id`**, LangGraph loads the latest checkpoint plus any pending task writes.
2. **In `@entrypoint` / `@task`:** When the entrypoint function re-runs on resume:
   - Each call to a `@task` function checks the checkpointer for a recorded return value at that task position/name.
   - **Hit:** Immediately returns a resolved future carrying the checkpointed value—the task body does **not** run again!
   - **Miss:** Executes the task body, records the result in the checkpointer, and returns it.
3. **In `StateGraph`:** Completed supersteps advance the checkpoint cursor; pending writes from succeeded sibling nodes in a failed superstep are persisted and skipped on `invoke(None, config)`.
4. **During `durability="sync"`**, every superstep barrier blocks until the checkpointer write finishes before planning the next superstep.

> **Important Nuance:** When a workflow hits an `interrupt()` inside a node and resumes later with `Command(resume=...)`, the *node itself* restarts from line 1. Any non-deterministic or side-effectful code *before* `interrupt()` inside that same node **will re-execute** unless placed in a prior node or wrapped in `@task`!

## 6. Architecture & Execution Flow

```mermaid
flowchart TB
    RUN1(["Run 1: workflow.invoke(input, config)"]) --> T1["@task reserve_inventory\nEXECUTED -> saved 'RES-101'"]
    T1 --> CP[("Checkpointer\nSaved: reserve_inventory='RES-101'")]
    CP --> T2["@task charge_payment\nCRASHES (Timeout/Restart)"]
    T2 -. "Resume same thread_id\nworkflow.invoke(None, config)" .-> REPLAY["Replay entrypoint"]
    REPLAY --> HIT["@task reserve_inventory\nCACHE HIT -> returns 'RES-101'\n(NOT re-executed!)"]
    HIT --> T2R["@task charge_payment\nSUCCEEDS (with idempotency key)"]
    T2R --> DONE(["Completed Output"])
```

## 7. Important APIs, Classes, Methods & Parameters

- **`from langgraph.func import entrypoint, task`**:
  - `@entrypoint(checkpointer=InMemorySaver(), store=..., context_schema=...)`
  - `@task` or `@task(retry_policy=RetryPolicy(...), cache_policy=CachePolicy(...))`
  - Calling `future = my_task(arg)` returns a future; call `future.result()` to retrieve the memoized value.
- **`durability="sync" | "async" | "exit"`**:
  - Passed to `graph.invoke(..., durability="sync")` / `stream(..., durability="async")`.
  - Replaces deprecated `checkpoint_during=True/False`.
- **`graph.invoke(None, config=...)`**: Resumes from the latest checkpoint (useful after crashes).
- **`graph.invoke(Command(resume=value), config=...)`**: Resumes from an `interrupt()`.
- **`from langgraph.checkpoint.memory import InMemorySaver`**: In-memory saver for offline tests; swap for Postgres/SQLite/Redis savers in production.

## 8. Syntax & Code Explanations

```python
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.func import entrypoint, task
from langgraph.types import RetryPolicy

@task
def reserve_inventory(order_id: str) -> str:
    # Side effect runs ONCE per thread_id; result is checkpointed
    return f"RES-{order_id}"

@task(retry_policy=RetryPolicy(max_attempts=2, initial_interval=0.01, jitter=False))
def charge_payment(reservation_id: str, idempotency_key: str) -> str:
    return f"PAID:{reservation_id}:{idempotency_key}"

@entrypoint(checkpointer=InMemorySaver())
def checkout_workflow(order_id: str) -> dict[str, str]:
    # Calling .result() persists/replays the task return deterministically
    res_id = reserve_inventory(order_id).result()
    receipt = charge_payment(res_id, f"idem-{order_id}").result()
    return {"reservation": res_id, "receipt": receipt}
```

- Because `reserve_inventory` is a `@task`, its output `"RES-42"` is persisted immediately. If `charge_payment` crashes and the workflow resumes on the same `thread_id`, `reserve_inventory` returns `"RES-42"` straight from the checkpoint without running again!

## 9. Step-by-Step Implementation

1. Attach a persistent checkpointer (`InMemorySaver` locally; Postgres checkpointer in production) and assign a unique `thread_id` per workflow instance.
2. Pick the right **`durability`** mode (`"sync"` for critical side effects, `"async"` for balanced apps, `"exit"` for fast ephemeral runs).
3. Wrap **every** side effect, API call, LLM call, `uuid4()`, and `datetime.now()` inside a `@task` (Functional API) or separate node (Graph API).
4. Pass **idempotency keys** to external mutation APIs (payments, email, ticket creation) to survive crashes mid-HTTP call before the checkpoint commits.
5. Never place side effects directly before `interrupt()` inside the same node—isolate them upstream or in a `@task`.
6. Write a crash-resume integration test asserting that step 1 runs **exactly once** when step 2 fails and resumes.

## 10. Practical Examples

See the complete offline runnable script at [`code/01_durable_execution.py`](./code/01_durable_execution.py), which demonstrates:

1. **`@entrypoint` + `@task`** crash recovery: task 1 executes and saves its result, task 2 crashes on the first run, and resuming the same `thread_id` finishes cleanly with **`reserve_calls == 1`**.
2. **`StateGraph` with explicit `durability="sync"` and `durability="exit"`**, verifying checkpoint history behavior across both modes.

## 11. Expected Output

> **Note:** Output below is **illustrative** (`langgraph` is not preinstalled in this audit environment).

```text
=== 1. @entrypoint / @task Crash Recovery ===
Run 1 crashed as expected at charge_payment (reserve_calls=1, charge_calls=1)
Run 2 resumed: {'reservation': 'RES-ord-100', 'receipt': 'PAID:RES-ord-100:idem-ord-100'}
Call counts after resume: reserve_calls=1 (replayed!), charge_calls=2

=== 2. StateGraph durability="sync" vs durability="exit" ===
durability='sync' checkpoints recorded: 4
durability='exit' checkpoints recorded: 1
All durable execution assertions passed.
```

## 12. Real-World Applications

- **Order Checkout & Billing Workflows:** Inventory reservation, payment capture, invoice PDF, and confirmation email survive server restarts with zero double charges.
- **Human-in-the-Loop Approvals:** Pause workflows for manager sign-off over days, persisting full state durably until `Command(resume=...)` arrives.
- **ETL & Research Pipelines:** Multi-stage ingestion resumes at the exact failed stage rather than re-scraping thousands of pages.
- **Regulated Financial/Healthcare Agents:** `durability="sync"` guarantees a complete, auditable checkpoint log before every external action.

## 13. Advantages & Limitations

**Advantages**
- Built right into LangGraph—no separate durable execution engine required for most agent workflows.
- Clean replay semantics via `@entrypoint`/`@task` or `StateGraph` supersteps.
- Explicit latency-vs-safety knob via `durability="sync" | "async" | "exit"`.

**Limitations**
- `"sync"` mode adds database write latency at every superstep.
- Replay determinism requires discipline: accidental `random`/`time.time()` outside `@task` causes divergent replays.
- External APIs without idempotency keys still have a narrow "executed remotely, crashed before checkpoint write" window.

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Using deprecated `checkpoint_during=False` | Deprecation warning in `>=1.0.0` | Replace with `durability="exit"` (or `"async"` / `"sync"`). |
| Calling `uuid4()` or `POST /charge` directly in `@entrypoint` body (outside `@task`) | Generates a new ID or double-charges on resume | Wrap all side effects and non-determinism in `@task` (or dedicated nodes). |
| Placing side effects before `interrupt()` in the same node | Side effect runs twice when resumed with `Command(resume=...)` | Move the side effect into an earlier node or wrap it in `@task`. |
| Using `InMemorySaver` in multi-process production | Crashes/restarts wipe all checkpoints | Use a durable checkpointer (e.g., Postgres) in production. |
| Calling `workflow.invoke(same_input, config)` instead of `None` on resume | Starts a fresh run instead of resuming | Pass `None` to resume from checkpoint (or `Command(resume=...)` after interrupt). |

## 15. Best Practices

- **Default to `durability="sync"`** for workflows with payments, external mutations, or compliance requirements; drop to `"async"` or `"exit"` only when benchmarks justify it.
- **Combine `@task` memoization with upstream idempotency keys** for true end-to-end safety.
- **Keep task inputs/outputs small and serializable** (IDs/JSON dicts, not open sockets or large binaries).
- **Test crash-and-resume explicitly** in CI using injected faults on task #2.

## 16. Comparison with Related Concepts

| `durability` Mode | Persists When? | Crash Recovery | Overhead | Best For |
| :--- | :--- | :--- | :--- | :--- |
| **`"sync"`** | Before every next step | Complete (zero lost completed steps) | Highest | Finance, approvals, critical agents |
| **`"async"`** | Background write during next step | High (tiny in-flight flush window) | Moderate | Balanced production workloads |
| **`"exit"`** | Only on completion/interrupt/error | Minimal (mid-run crash loses progress) | Lowest | Fast stateless-like chat turns |

## 17. Key Takeaways

1. Use **`durability="sync" | "async" | "exit"`** in LangGraph `>=1.0.0` (replacing `checkpoint_during`).
2. Wrap every side effect and non-deterministic call in **`@task`** (Functional API) or its own graph node.
3. On resume, completed `@task` calls return **checkpointed values without re-executing**.
4. Pair LangGraph durability with **external idempotency keys** to close the mid-request crash window.
5. Pass `None` (crash recovery) or `Command(resume=...)` (interrupt recovery) with the same `thread_id`.

## 18. Interview Questions & Answers

1. **Q: How do the three `durability` modes (`"sync"`, `"async"`, `"exit"`) differ?**
   **A:** `"sync"` blocks at every step boundary until the checkpoint write finishes (safest, highest latency). `"async"` writes checkpoints in the background while advancing (balanced throughput, tiny crash window). `"exit"` writes only when execution ends, interrupts, or errors (fastest, no mid-run crash recovery).

2. **Q: Why must `datetime.now()` or `uuid.uuid4()` be placed inside a `@task` rather than directly inside an `@entrypoint`?**
   **A:** When resuming a workflow, LangGraph replays the `@entrypoint` function from the top. Values produced *outside* `@task` would change on replay, breaking determinism and downstream idempotency keys.

3. **Q: What happens when a node calls `interrupt()` *after* sending an email inside the same node?**
   **A:** On `Command(resume=...)`, LangGraph restarts that node from its first line, so the email would be sent **a second time**. Fix it by moving the email send into a prior node or wrapping it inside a `@task`.

4. **Q: Does LangGraph's checkpointer alone guarantee "exactly-once" external API execution?**
   **A:** No—if the process crashes *after* the remote API completes the mutation but *before* the checkpoint write commits, resuming will retry the call. Pass an **idempotency key** derived deterministically from `thread_id`/step to the external API to achieve true exactly-once semantics.

5. **Q: What replaced `checkpoint_during=True/False` in LangGraph `>=1.0.0`?**
   **A:** The `durability` parameter (`"sync"`, `"async"`, or `"exit"`) on `invoke`, `ainvoke`, `stream`, and `astream`.

## 19. Official Documentation & References

- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [Use Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
