# Notes — Resuming Execution

> Module: **09 — Human-in-the-Loop** | Subtopic: **06**

---

## 1. Introduction

In a real web application, the process that *starts* a LangGraph run is rarely the same process that *resumes* it. A FastAPI endpoint might start a workflow, hit an `interrupt()`, store the `thread_id` in PostgreSQL, return HTTP 202, and shut down during a deploy. Hours later, a different worker container receives a webhook carrying the human's decision and must resume execution accurately—without double-running completed work or losing state.

## 2. What Is the Concept?

**Resuming execution** is the act of continuing a checkpointed graph run from its last saved super-step or pending interrupt using its `thread_id` (and optionally a specific `checkpoint_id`). Depending on *why* execution stopped, LangGraph provides distinct, well-defined resume inputs:

| Pause / Stop Reason | How to Detect It | Correct Resume Call |
| :--- | :--- | :--- |
| Single dynamic `interrupt()` | `len(snap.interrupts) == 1` | `graph.invoke(Command(resume=value), config)` |
| Multiple parallel `interrupt()`s | `len(snap.interrupts) > 1` | `graph.invoke(Command(resume={id: val, ...}), config)` |
| Static `interrupt_before` / `interrupt_after` | `snap.next` non-empty, `snap.interrupts == ()` | `graph.invoke(None, config)` |
| After out-of-band `update_state()` | `updated_cfg` returned by `update_state` | `graph.invoke(None, updated_cfg)` |
| Crash / transient worker failure | `snap.next` non-empty, `snap.interrupts == ()` | `graph.invoke(None, config)` |
| Replay from historical checkpoint | `old_snap.config` has older `checkpoint_id` | `graph.invoke(None, old_snap.config)` |

## 3. Why It Is Important

- **Stateless Web Tiers:** Any worker can resume any paused `thread_id` as long as it connects to the shared checkpointer.
- **Zero Duplicate Work:** Completed upstream nodes are skipped automatically; only the interrupted/pending node runs.
- **Graceful Crash Recovery:** If a container gets OOM-killed mid-run, `invoke(None, config)` picks up from the last durable checkpoint.
- **Clean Double-Resume Protection:** Inspecting `get_state(config)` before resuming prevents duplicate webhooks or UI double-clicks from corrupting workflows.

## 4. Core Concepts & Terminology

- **`thread_id`:** Partition key identifying a single durable execution thread in the checkpointer.
- **Checkpointer Backend Swap:** Graph code stays identical when switching from `InMemorySaver` (dev/tests) to `SqliteSaver` (local persistence) or `PostgresSaver` (multi-worker production).
- **Double-Resume / Stale-Resume Guard:** Checking `snap.interrupts` (or matching expected `interrupt_id`) *before* calling `invoke(Command(resume=...))`.
- **Streaming Across Interrupts:** `graph.stream(..., stream_mode="updates")` yields each node update dict and ends with an `"__interrupt__"` chunk when paused.
- **Replay vs Fork:** Passing `None` with an older `checkpoint_id` **replays** from that snapshot; passing `update_state(old_cfg, ...)` first **forks** with modified state.

## 5. How It Works Internally

When a **new worker** compiles the same `StateGraph` topology against the **shared checkpointer**:
1. The worker calls `snap = new_graph.get_state({"configurable": {"thread_id": tid}})`.
2. LangGraph deserializes the latest checkpoint for `tid` (state values, next scheduled nodes, pending writes, and pending `Interrupt` objects).
3. The worker checks `snap.interrupts`:
   - If non-empty, it passes `Command(resume=...)` with the same `thread_id`.
   - If empty and `snap.next` is non-empty (static breakpoint or crash), it passes `None`.
   - If both `snap.interrupts` and `snap.next` are empty, the thread is **already completed**—return the saved result idempotently rather than re-running!
4. LangGraph replays only the pending task(s) from the checkpoint, commits state updates, and advances until the next interrupt or `END`.

## 6. Architecture & Execution Flow

```mermaid
sequenceDiagram
    participant API1 as Worker A (Initial Run)
    participant DB as Shared Checkpointer
    participant UI as Reviewer UI
    participant API2 as Worker B (After Deploy)

    API1->>DB: invoke(input, thread_id="T-7")
    DB-->>API1: Save checkpoint + __interrupt__ (id="abc")
    API1-->>UI: Return 202 {thread_id: "T-7", interrupt_id: "abc", value: ...}
    Note over API1,API2: Worker A terminates / restarts!
    UI->>API2: POST /threads/T-7/resume {interrupt_id: "abc", decision: ...}
    API2->>DB: get_state(thread_id="T-7")
    DB-->>API2: Verify interrupt "abc" is still pending
    API2->>DB: invoke(Command(resume=decision), thread_id="T-7")
    DB-->>API2: Complete remaining nodes -> END
    API2-->>UI: Return 200 final state
```

## 7. Important APIs, Classes, Methods & Parameters

| API | Module / Object | Role in Resuming |
| :--- | :--- | :--- |
| `Command(resume=value)` | `langgraph.types` | Resume a single pending dynamic `interrupt()` |
| `Command(resume={id: val})` | `langgraph.types` | Resume multiple parallel `interrupt()` calls explicitly |
| `graph.invoke(None, config)` | Compiled graph | Resume static breakpoints, `update_state()`, crashes, or replays |
| `graph.stream(..., stream_mode="updates")` | Compiled graph | Observe node-by-node progress and `__interrupt__` events |
| `graph.get_state(config)` | Compiled graph | Check `.values`, `.next`, and `.interrupts` before resuming |
| `graph.get_state_history(config)` | Compiled graph | Locate earlier `checkpoint_id` values for replay |
| `InMemorySaver` | `langgraph.checkpoint.memory` | Dev/test checkpointer (swap for `SqliteSaver`/`PostgresSaver` in prod) |

## 8. Syntax & Code Explanations

### Safe Idempotent Resume Helper (Handling Double-Clicks)
```python
def safe_resume(graph, thread_id: str, expected_interrupt_id: str, decision: dict) -> dict:
    config = {"configurable": {"thread_id": thread_id}}
    snap = graph.get_state(config)

    if not snap.values and not snap.next:
        raise KeyError(f"Unknown thread_id: {thread_id}")
    if not snap.interrupts:
        # Already resumed/completed -> return current state idempotently or return 409
        return {"status": "already_completed", "values": snap.values}

    pending_ids = {intr.id for intr in snap.interrupts}
    if expected_interrupt_id not in pending_ids:
        raise ValueError(
            f"Stale interrupt_id {expected_interrupt_id!r}; pending={sorted(pending_ids)}"
        )

    return graph.invoke(Command(resume=decision), config)
```

Validating `expected_interrupt_id` prevents a stale browser tab from accidentally answering a *later* `interrupt()` call in a multi-step workflow!

### Streaming Across Pause & Resume
```python
for event in graph.stream(initial_input, config, stream_mode="updates"):
    if "__interrupt__" in event:
        print("Paused:", event["__interrupt__"][0].value)
    else:
        print("Node update:", event)

for event in graph.stream(Command(resume=decision), config, stream_mode="updates"):
    print("Resumed update:", event)
```

## 9. Step-by-Step Implementation

1. Isolate the checkpointer factory (`checkpointer = InMemorySaver()`) so tests share one instance and production injects `PostgresSaver`.
2. Give every workflow run a globally unique, unguessable `thread_id` (e.g., UUIDv4) and store ownership metadata (`user_id`, `role_required`) in your application database.
3. On initial invocation, stream or invoke and persist any pending `Interrupt.id` and `.value` for the UI/notification queue.
4. Build a `safe_resume()` gateway checking: (a) authz, (b) thread exists, (c) `expected_interrupt_id` matches `snap.interrupts`.
5. Use `invoke(Command(resume=...))` for dynamic interrupts, `Command(resume={id: val})` for parallel branches, and `invoke(None, config)` for static breakpoints or crash recovery.
6. Handle completed threads (`not snap.next and not snap.interrupts`) idempotently.

## 10. Practical Example

See [code/01_resuming_execution.py](./code/01_resuming_execution.py). It demonstrates:
1. **Simulated process restart handoff:** Graph instance A pauses and is discarded; Graph instance B (newly compiled around the shared checkpointer) inspects `get_state(config)`, verifies `interrupt.id`, and resumes cleanly.
2. **Double-resume guard:** Calling `safe_resume()` a second time detects the thread is already finished instead of re-executing.
3. **Streaming updates across pause & resume** using `stream_mode="updates"`.
4. **Static breakpoint / crash recovery** via `invoke(None, config)` and **historical replay** using an older `checkpoint_id`.

## 11. Expected Output

> **Note:** Output below is *illustrative* (`langgraph` is not preinstalled in the audit environment).

```text
=== Part 1: Cross-instance handoff (simulated restart) ===
Worker A paused | thread_id=handoff-1 | interrupt_id=intr-demo
Worker B resumed via safe_resume | status=completed | final=executed
Worker B duplicate resume check | status=already_completed

=== Part 2: Streaming updates across pause and resume ===
Initial stream events: ['prepare', '__interrupt__']
Resume stream events: ['review', 'execute']

=== Part 3: Static breakpoint recovery & historical replay ===
Paused at static breakpoint: ('execute',)
After invoke(None): executed=True
Replayed from historical checkpoint: ('execute',) -> executed=True

All resuming execution assertions passed.
```

## 12. Real-World Applications

- **Webhook-Driven Approvals:** Slack/Teams interactive button clicks resume a thread in a stateless serverless API.
- **Distributed Worker Queues:** Long-running agent jobs survive container evictions and Kubernetes rollouts.
- **Multi-Day Business Processes:** Loan underwriting or legal sign-offs stay paused over weekends with zero RAM overhead.
- **Support Escalation Handoffs:** Tier-1 agent pauses and hands `thread_id` + UI payload to a Tier-2 supervisor.

## 13. Advantages & Limitations

### Advantages
- Decouples workflow lifetime from server/process lifetime completely.
- Safe against network retries when guarded with `expected_interrupt_id`.
- Streaming gives responsive UI progress before and after pauses.

### Limitations
- **Checkpointer schema drift:** If you rename nodes or break state `TypedDict` compatibility while threads are paused for weeks, resuming old checkpoints can fail. Version your graphs or drain pending threads before breaking changes!
- `InMemorySaver` loses all state on real process exit—never use it in production.
- Concurrent resume requests for the same `thread_id` should be serialized with a database lock or optimistic concurrency check in your API layer.

## 14. Common Mistakes & Troubleshooting

1. **Passing `initial_input` instead of `None` or `Command(resume=...)`:** Starts a brand-new run from `START` rather than resuming.
2. **Using `InMemorySaver` across two separate `build_graph()` calls that each instantiate their own `InMemorySaver()`:** The second graph has an empty store and can't find the paused `thread_id`!
3. **Not checking `expected_interrupt_id`:** A stale Slack button click can accidentally answer a *second* unrelated `interrupt()` on the same thread.
4. **Assuming `Command(resume=...)` works on a static `interrupt_before` breakpoint:** Use `invoke(None, config)` for static breakpoints.
5. **Breaking graph topology with long-lived paused threads:** Renaming a paused node causes resume deserialization failures.

## 15. Best Practices

- Always pass `checkpointer` *into* your graph builder (`build_graph(checkpointer)`) rather than instantiating it inside.
- Verify **authentication + authorization** before calling `safe_resume()`—never let an arbitrary user guess a `thread_id`.
- Match `expected_interrupt_id` on every resume request to stop stale double-clicks.
- Use `stream_mode="updates"` when building live UIs so users see progress immediately before the pause.
- Plan a **graph-versioning strategy** (or short approval TTLs) for production workflows that may pause for days.

## 16. Comparison with Related Concepts

| Action | Call | Starts From | Modifies State Before Running? |
| :--- | :--- | :--- | :--- |
| **Fresh run** | `invoke(input_dict, new_cfg)` | `START` | Sets initial input |
| **Resume dynamic interrupt** | `invoke(Command(resume=val), cfg)` | Beginning of interrupted node | Injects resume value |
| **Resume static breakpoint** | `invoke(None, cfg)` | `.next` scheduled node | No |
| **Replay old checkpoint** | `invoke(None, old_cp_cfg)` | `.next` of `old_cp_cfg` | No |
| **Fork old checkpoint** | `update_state(old_cp_cfg, vals)` then `invoke(None, new_cfg)` | `.next` of forked checkpoint | Yes (via reducers) |

## 17. Key Takeaways

- Always share a **single persistent checkpointer** across workers; inject it into `build_graph(checkpointer)`.
- Use `Command(resume=...)` for dynamic interrupts and `invoke(None, config)` for static breakpoints, `update_state()`, and crash recovery.
- Guard every resume endpoint against **missing threads**, **already-completed threads**, and **stale `interrupt_id`s**.
- Keep `thread_id` unguessable and enforce RBAC before resuming.

## 18. Interview Questions & Answers

1. **Q: How can a different server process resume a LangGraph workflow that paused hours earlier?**
   **A:** Because execution state, pending writes, next scheduled nodes, and interrupt metadata are stored in a shared persistent checkpointer (e.g., `PostgresSaver`) keyed by `thread_id`. The new worker simply compiles the same graph with that checkpointer and invokes `Command(resume=...)` with the same `thread_id`.

2. **Q: Why should a resume API validate `expected_interrupt_id` before calling `Command(resume=...)`?**
   **A:** In multi-step workflows, a user might double-click or click an old notification card from Step 1 after the graph has already moved to Step 2's interrupt. Checking `expected_interrupt_id` against `snap.interrupts` rejects stale resumes instead of feeding Step 1's answer into Step 2.

3. **Q: What happens when you invoke a graph with `None` on a thread that hit `interrupt_before=["execute"]`?**
   **A:** LangGraph loads the latest checkpoint for `thread_id` and executes the scheduled `.next` node (`"execute"`) directly without restarting from `START`.

4. **Q: What risk arises when deploying code changes while thousands of threads are paused in production?**
   **A:** Renaming/removing paused nodes or making incompatible state-schema changes can break deserialization or routing when old threads resume. Teams mitigate this by maintaining backward-compatible state fields, draining paused runs, or pinning graph versions per `thread_id`.

5. **Q: How do you handle `Command(resume=...)` when a thread has *already* completed?**
   **A:** Check `graph.get_state(config)` first: if both `snap.interrupts` and `snap.next` are empty, treat the request as already completed (return the stored result or HTTP 409 Conflict) instead of invoking again.

## 19. Official Documentation & References

- [Interrupts Guide](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)
- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution)
- [Time Travel Guide](https://docs.langchain.com/oss/python/langgraph/use-time-travel)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
