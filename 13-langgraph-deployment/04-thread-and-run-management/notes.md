# Notes — Thread and Run Management

> Module: **13 — LangGraph Deployment** | Lesson: **04**

---

## 1. Introduction

Real-world users do not treat AI agents like synchronous calculators. They send a second follow-up message while the agent is still thinking, close their laptop mid-stream, wait three hours before approving a refund, or expect a daily briefing at 08:00 UTC. **Thread and Run Management** provides the concurrency controls, durable checkpoint timelines, cancellation actions, and scheduling primitives required to keep stateful agents predictable under messy real-world usage.

## 2. What Is the Concept?

In LangGraph Server:

- A **Thread** is a durable, ordered sequence of **checkpoints** representing a conversation or long-running workflow. Its status reflects what is currently happening on it (`idle`, `busy`, `interrupted`, `error`).
- A **Run** is a single execution attempt of an assistant (against a thread or statelessly). Multiple runs can target the same thread over time—or simultaneously, in which case `multitask_strategy` governs concurrency.
- A **Cron** is a recurring schedule (standard 5-field cron expression) that automatically spawns runs on an assistant or specific thread.

## 3. Why It Is Important

- **Prevents state corruption under concurrency:** Explicit double-texting strategies eliminate race conditions when two messages arrive milliseconds apart.
- **Enables resilient UX:** Background runs, `on_disconnect="continue"`, and `after_seconds` let slow multi-minute research jobs survive closed tabs and mobile network drops.
- **Supports safe recovery & auditing:** Checkpoint history and time-travel forking let engineers inspect exactly where a run drifted, edit state as a specific node, and replay without mutating the original branch.
- **Automates proactive agents:** Built-in cron jobs eliminate external crontab servers for scheduled digests, monitoring sweeps, and follow-up nudges.

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **Thread Status** | Aggregate lifecycle state: `"idle"`, `"busy"`, `"interrupted"`, or `"error"`. |
| **Run Status** | Individual execution state: `"pending"`, `"running"`, `"success"`, `"error"`, `"timeout"`, or `"interrupted"`. |
| **Double-Texting** | Sending a new run request to a thread that already has a `"pending"` or `"running"` run. |
| **`multitask_strategy`** | Concurrency policy: `"reject"`, `"enqueue"`, `"interrupt"`, or `"rollback"`. |
| **Checkpoint** | Immutable snapshot of graph state, next nodes, and metadata saved after every Pregel superstep. |
| **Forking (Time Travel)** | Creating a new branch from a historical `checkpoint_id` via `threads.update_state()` and re-running from that point. |
| **`on_disconnect`** | Behavior when a streaming client drops: `"cancel"` (default on some clients) or `"continue"`. |
| **`on_completion`** | For stateless runs: `"delete"` (clean up ephemeral thread) or `"keep"` (retain for audit). |
| **Cron Job** | Server-managed recurring trigger executing an assistant on a schedule with optional `end_time`. |

## 5. How It Works Internally

1. **Thread Locking & Status Transitions:** When a run is submitted to `thread_id`, the server checks active runs for that thread inside a transactional DB lock before accepting or rejecting according to `multitask_strategy`.
2. **Checkpoint Appending:** As the worker finishes each superstep, it writes a checkpoint row linking `parent_checkpoint_id → checkpoint_id`. Interrupted runs persist pending interrupt payloads and mark the thread `"interrupted"`.
3. **Cancellation Semantics:**
   - `action="interrupt"` cancels the active worker loop cleanly while **keeping** checkpoints saved up to the interruption point.
   - `action="rollback"` cancels the active run and **deletes** checkpoints written during that run, restoring the thread to its pre-run state.
4. **Forking:** `POST /threads/{id}/state` with `checkpoint_id` + `values` + `as_node` writes a new checkpoint whose parent is the historical checkpoint (preserving the original branch untouched).
5. **Cron Scheduler:** A background coordinator polls due cron rows, inserts runs with deterministic idempotency metadata, and advances `next_run_date`.

## 6. Architecture & Execution Flow

```mermaid
stateDiagram-v2
    [*] --> idle : "POST /threads"
    idle --> busy : "run created (pending -> running)"
    busy --> idle : "run success"
    busy --> interrupted : "interrupt() hit or cancel(interrupt)"
    busy --> error : "unhandled exception / timeout"
    interrupted --> busy : "run with command.resume"
    error --> busy : "retry or fork via update_state()"
    busy --> busy : "double-text: enqueue / interrupt / rollback"
    busy --> idle : "cancel(rollback) restores pre-run checkpoint"
```

## 7. Important APIs, Classes, Methods & Parameters

### Double-Texting Policies (`multitask_strategy`)

| Strategy | Active Run Behavior | New Run Behavior | Checkpoints Saved | Best Use Case |
| :--- | :--- | :--- | :--- | :--- |
| **`"reject"`** | Keeps running | Rejected with HTTP `409 Conflict` | Active run only | Strict forms, payment workflows |
| **`"enqueue"`** | Keeps running to completion | Queued FIFO behind active run | Both runs sequentially | Multi-step task queues, batch chat |
| **`"interrupt"`** | Interrupted immediately (partial state kept) | Starts immediately | Partial state + new run | Fast chat where user redirects agent |
| **`"rollback"`** | Cancelled and rolled back (partial checkpoints deleted) | Starts from pre-run checkpoint | New run only | Atomic edits / clean "Oops, let me rephrase" |

### Core SDK Methods (`client.threads`, `client.runs`, `client.crons`)

| Method | Purpose |
| :--- | :--- |
| `client.threads.create(thread_id=..., metadata=..., if_exists=...)` | Create a durable thread (supports idempotent UUIDs). |
| `client.threads.get_state(thread_id, checkpoint_id=...)` | Fetch latest or historical checkpoint state. |
| `client.threads.update_state(thread_id, values, as_node=..., checkpoint_id=...)` | Edit state or fork history from a prior checkpoint. |
| `client.threads.get_history(thread_id, limit=..., before=...)` | Inspect newest-first checkpoint lineage. |
| `client.runs.create(thread_id, assistant_id, input=..., multitask_strategy=..., after_seconds=..., webhook=...)` | Launch background or delayed run. |
| `client.runs.cancel(thread_id, run_id, wait=..., action="interrupt"|"rollback")` | Cancel a running job cleanly or roll it back. |
| `client.runs.join(thread_id, run_id)` | Block until a background run finishes and return final values. |
| `client.runs.list(thread_id, limit=..., status=...)` | Audit recent runs on a thread. |
| `client.crons.create(assistant_id, schedule="0 8 * * *", input=..., metadata=...)` | Schedule recurring stateless runs. |
| `client.crons.create_for_thread(thread_id, assistant_id, schedule=..., input=...)` | Schedule recurring runs appending to one thread. |

## 8. Syntax & Code Explanations

### Handling Double-Texting & Disconnections

```python
run = await client.runs.create(
    thread_id=thread_id,
    assistant_id="support_agent",
    input={"messages": [{"role": "user", "content": "Actually cancel that search and check invoice #9"}]},
    multitask_strategy="rollback",   # Undo partial work from the superseded run
    on_disconnect="continue",        # Keep executing if caller disconnects
    webhook="https://app.example.com/webhooks/langgraph",
)
```

### Resuming an Interrupted Thread (Human-in-the-Loop)

```python
state = await client.threads.get_state(thread_id)
if state["next"]:  # Graph is paused at interrupt()
    final_state = await client.runs.wait(
        thread_id=thread_id,
        assistant_id="support_agent",
        command={"resume": {"approved": True, "reviewer": "maya@example.com"}},
    )
```

## 9. Step-by-Step Implementation

1. **Create threads with explicit metadata** (`user_id`, `tenant_id`, `channel`, `case_id`) for fast search and auth scoping.
2. **Select an explicit `multitask_strategy` per endpoint/UI flow** rather than relying on defaults silently.
3. **Implement idempotency on delayed/webhook runs** so retries do not double-charge or double-email users.
4. **Add checkpoint TTL policies** in `langgraph.json` (`checkpointer.ttl`) to bound PostgreSQL storage growth on high-volume apps.
5. **Monitor `interrupted` and `error` threads** via scheduled `/threads/search` alerts so human-in-the-loop queues never stall silently.

## 10. Practical Examples

### Example A: Time-Travel Forking from a Historical Checkpoint

```python
history = await client.threads.get_history(thread_id, limit=5)
# Pick an earlier checkpoint before a bad tool decision
target = history[2]

fork_cfg = await client.threads.update_state(
    thread_id=thread_id,
    checkpoint_id=target["checkpoint"]["checkpoint_id"],
    values={"approved_budget": 500},
    as_node="budget_review",
)

# Re-run from the forked checkpoint with input=None
replayed = await client.runs.wait(
    thread_id=thread_id,
    assistant_id="procurement_agent",
    input=None,
    checkpoint=fork_cfg["checkpoint"],
)
```

### Example B: Recurring Morning Briefing Cron Job

```python
cron = await client.crons.create(
    assistant_id="ops_digest",
    schedule="0 8 * * 1-5",  # Weekdays at 08:00 UTC
    input={"messages": [{"role": "user", "content": "Generate daily incident summary."}]},
    metadata={"owner": "sre-team"},
    on_run_completed="keep",
)
print("Scheduled cron_id:", cron["cron_id"], "next:", cron["next_run_date"])
```

### Example C: Offline Orchestrator Simulator

See [code/01_thread_and_run_management.py](./code/01_thread_and_run_management.py) for a runnable pure-Python simulator covering all four `multitask_strategy` modes, checkpoint rollback vs. interrupt, time-travel forking, HITL resume, and 5-field cron validation.

## 11. Expected Output

> **Illustrative Expected Output:** `langgraph` and `langgraph-sdk` are not preinstalled in this audit environment. Below is representative output for a cron job creation.

```text
Scheduled cron_id: 9b21c8e4-4e6f-41ad-9f2a-1d3f5a7b8c9d next: 2026-01-02T08:00:00Z
```

Running `python code/01_thread_and_run_management.py` executes offline assertions for `reject`, `enqueue`, `interrupt`, `rollback`, checkpoint history/forking, HITL resume, and cron parsing.

## 12. Real-World Applications

- **Customer Support Chat:** `multitask_strategy="interrupt"` or `"rollback"` so rapid back-to-back user messages yield one coherent answer instead of two stale replies.
- **Financial / Refund Approvals:** Thread pauses in `"interrupted"` status until a supervisor approves via a Slack button that posts `command={"resume": ...}`.
- **Scheduled Compliance Audits:** Weekday crons launching stateless runs (`on_run_completed="keep"`) with webhook delivery to Slack or Jira.

## 13. Advantages & Limitations

### Advantages
- Deterministic concurrency handling built directly into the runtime.
- Non-destructive time travel makes debugging agent regressions dramatically faster.
- Built-in delayed (`after_seconds`) and recurring (`crons`) execution without separate Celery Beat infrastructure.

### Limitations
- **Unbounded checkpoint growth:** Long-running threads with large message histories inflate Postgres tables unless TTL/summarization is configured.
- **Rollback is only for graph state:** `multitask_strategy="rollback"` deletes checkpoints—it **cannot** undo external side effects (emails sent, Stripe charges, DB writes).
- **Cron timezone discipline:** Cron expressions execute in UTC unless your app converts user local times into UTC/IANA schedules intentionally.

## 14. Common Mistakes & Troubleshooting

| Symptom | Root Cause | Fix |
| :--- | :--- | :--- |
| Duplicate emails after `rollback` | Side-effecting node already executed before cancellation | Gate irreversible actions behind idempotency keys or HITL `interrupt()`. |
| `409 Conflict` bursts during fast typing | Default or explicit `multitask_strategy="reject"` | Debounce client inputs or switch to `"enqueue"` / `"rollback"`. |
| Resuming `interrupt()` restarts from `START` | Passed `input={...}` instead of `command={"resume": ...}` | Resume paused threads with `command={"resume": payload}` (and `input=None`). |
| Thread table growing gigabytes/month | Ephemeral single-shot jobs leaving threads behind | Use stateless `/runs/*` with `on_completion="delete"` and configure checkpoint TTL. |

## 15. Best Practices

1. **Always pass `on_completion="delete"`** for high-volume stateless workflows that don't require historical replay.
2. **Use `reject` for irreversible transactional threads** and `enqueue`/`interrupt`/`rollback` for conversational UX.
3. **Never expect `rollback` to revert external API calls**—design tool calls with idempotency keys.
4. **Configure `checkpointer.ttl` in `langgraph.json`** for production retention hygiene.
5. **Store `run_id` alongside UI messages** so support engineers can jump straight to the exact LangSmith trace and checkpoint.

## 16. Comparison with Related Concepts

| Pattern | State Persistence | Concurrency Control | Best For |
| :--- | :--- | :--- | :--- |
| **Thread + Stateful Run** | Full checkpoint history | `multitask_strategy` per thread | Multi-turn chat, HITL approvals, time travel |
| **Stateless Run (`on_completion="delete"`)** | Ephemeral only | Independent per request | Classification, extraction, webhooks |
| **Cron Job (`crons.create`)** | Per-run or shared thread | Schedule-driven | Digests, periodic checks, follow-ups |

## 17. Key Takeaways

- Threads hold ordered immutable checkpoints; runs execute graphs on them; crons automate recurring triggers.
- Choose `multitask_strategy` (`reject`, `enqueue`, `interrupt`, `rollback`) deliberately—and remember `rollback` never undoes external side effects.
- Resume HITL threads via `command={"resume": ...}` and fork historical bugs via `update_state(..., checkpoint_id=..., as_node=...)`.
- Pair stateless runs with `on_completion="delete"` and checkpoint TTLs to keep Postgres lean.

## 18. Interview Questions & Answers

**Q1: Compare all four `multitask_strategy` options in LangGraph Server.**
*A:* `reject` fails the new run with HTTP `409`; `enqueue` runs it FIFO after the active run finishes; `interrupt` halts the active run keeping its partial checkpoints and starts the new run; `rollback` halts the active run, deletes its partial checkpoints, and restarts cleanly from the pre-run checkpoint.

**Q2: What is the critical limitation of `multitask_strategy="rollback"`?**
*A:* Rollback only removes LangGraph checkpoints from the database—it cannot undo external side effects that already occurred (e.g., sending an email, calling a payment API, or writing to an external database). Those tools must be idempotent or gated behind confirmation interrupts.

**Q3: How do you resume a thread paused by `interrupt()` over the API?**
*A:* Submit a new run on that `thread_id` with `command={"resume": value}` (and omit `input`). The worker reloads the interrupted checkpoint and passes `value` as the return value of `interrupt()`.

**Q4: Why does `threads.update_state()` take an `as_node` parameter?**
*A:* `as_node` tells the graph engine which node "produced" the manual state update so routing can determine the exact next edges/superstep to execute when resuming from the forked checkpoint.

**Q5: When should you use `crons.create()` vs. `crons.create_for_thread()`?**
*A:* `crons.create()` spawns stateless runs on each tick (best for independent daily reports or sweeps). `crons.create_for_thread()` appends every scheduled run to the same thread so the agent retains memory across scheduled invocations (e.g., an ongoing project check-in bot).

## 19. Official Documentation & References

- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
