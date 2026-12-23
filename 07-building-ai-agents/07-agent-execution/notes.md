# Notes — Agent Execution

> Module: **07 — Building AI Agents** | Lesson: **07**

---

## 1. Introduction

Demo agents run against clean mock data and happy-path APIs. Production agents run against **rate limits, flaky HTTP timeouts, malformed JSON, partial outages, and retried webhooks**. **Agent Execution** is the discipline of executing planned steps and tool actions **safely, deterministically, idempotently, and observably**.

---

## 2. What Is the Concept?

The **execution layer** translates an agent's chosen action (e.g., `send_receipt`, `fetch_metrics`, `update_ticket`) into real side effects or reads while enforcing:
1. **Bounded Retries:** Automatic retry with backoff *only* for transient errors (`TimeoutError`, `ConnectionError`, HTTP 429/503).
2. **Idempotency:** Each logical action carries an **idempotency key** so re-running the step returns the cached outcome instead of duplicating the side effect.
3. **Fault Isolation:** A permanent failure on step B does not silently corrupt step A's result or lose the audit log.
4. **Structured Execution Ledger:** Every step records `status` (`succeeded`, `failed`, `skipped_duplicate`), `attempts`, `output` or `error`, and key.

---

## 3. Why It Is Important

- **Prevent Double Side Effects:** Without idempotency, retrying after a timeout can charge a card twice or post duplicate Slack alerts.
- **Graceful Partial Completion:** Returning `"2/3 steps succeeded; step 'export_csv' failed (PermissionError)"` is vastly more actionable than throwing an opaque exception.
- **Predictable Recovery:** Separating execution retries (fast, deterministic Python) from LLM re-planning (slow, expensive) prevents wasting LLM tokens on transient blips.

---

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`RetryPolicy`** | LangGraph config (`langgraph.types.RetryPolicy`) attached to `add_node(..., retry=...)` for automatic node retries with exponential backoff. |
| **Transient Error** | Temporary failure likely to succeed on retry (`TimeoutError`, 429, 502/503/504). |
| **Permanent Error** | Failure that will fail identically on retry (`ValueError`, 400, 401, 403, 404). |
| **Idempotency Key** | Unique deterministic identifier per logical action (e.g., `f"{run_id}:{step_id}"`). |
| **Execution Ledger** | Dict/list recording completed keys and outcomes for replay safety and auditing. |
| **Compensation / Rollback** | Undo action run for completed mutating steps when a downstream critical step fails (Saga pattern). |

---

## 5. How It Works Internally

When a step arrives at the executor node:
1. Compute `idempotency_key = f"{run_id}:{step['id']}"`.
2. Check if `idempotency_key` already exists in the `ledger`. If so, mark `status="skipped_duplicate"` and **do not re-execute**.
3. Run the step inside a bounded retry loop (up to `max_attempts`):
   - On success → save result in `ledger`, append record with `status="succeeded"`.
   - On **transient** error → increment `attempts`, wait/backoff (in real prod), and retry up to `max_attempts`.
   - On **permanent** error (or exhausted retries) → **stop retrying immediately**, record `status="failed"` + reason, and continue or escalate per policy.
4. Emit a final summary distinguishing `succeeded`, `skipped_duplicate`, and `failed` counts.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S(["START"]) --> POP["fetch_next_step"]
    POP --> IDEM{"idempotency_key<br/>in ledger?"}
    IDEM -- "Yes" --> SKIP["Record skipped_duplicate"]
    IDEM -- "No" --> RUN["Execute action<br/>(bounded transient retries)"]
    RUN --> RES{"Outcome?"}
    RES -- "Success" --> OK["Save to ledger & succeeded"]
    RES -- "Transient & retries left" --> RUN
    RES -- "Permanent or exhausted" --> FAIL["Record failed (no loop!)"]
    SKIP --> MORE{"More steps?"}
    OK --> MORE
    FAIL --> MORE
    MORE -- "Yes" --> POP
    MORE -- "No" --> SUM["summarize_execution"] --> E(["END"])
```

---

## 7. Important APIs, Classes, Methods & Parameters

### Current APIs (`langgraph>=1.0.0`)

| API | Package | Purpose |
| :--- | :--- | :--- |
| `RetryPolicy(initial_interval, backoff_factor, max_interval, max_attempts, jitter, retry_on)` | `langgraph.types` | Declarative node-level retry policy passed via `builder.add_node("node", fn, retry_policy=...)`. |
| `StateGraph` | `langgraph.graph` | Orchestrates execution queue, ledger, and summary. |
| `ToolNode(tools, handle_tool_errors=...)` | `langgraph.prebuilt` | Safely surfaces tool failures back to an agent node. |
| `create_agent` | `langchain.agents` | Prebuilt agent harness (replaces deprecated `langgraph.prebuilt.create_react_agent`). |

> **Version Note:** Check your installed LangGraph 1.x signature — `add_node` supports `retry_policy=RetryPolicy(...)` in LangGraph 1.x (replacing the older `retry=` alias).

---

## 8. Syntax & Code Explanations

```python
from langgraph.types import RetryPolicy

policy = RetryPolicy(
    initial_interval=0.5,
    backoff_factor=2.0,
    max_interval=5.0,
    max_attempts=3,
    jitter=True,
    retry_on=(TimeoutError, ConnectionError),
)

builder.add_node("call_external_api", call_external_api, retry_policy=policy)
```

Notice `retry_on=(TimeoutError, ConnectionError)`: **never** blindly retry all `Exception` subclasses (such as `ValueError` or `PermissionError`), which wastes time and masks real bugs.

---

## 9. Step-by-Step Implementation

1. Define an `ExecutionState` with `steps`, `cursor`, `ledger` (idempotency map), `results` (`operator.add`), and `summary`.
2. Give every step an `id`, `action`, `payload`, and `retryable` / error classification rules.
3. Check `ledger` before calling any side-effecting action.
4. Retry transient exceptions up to `max_attempts`, failing fast on permanent exceptions.
5. Aggregate results in `summarize_execution` so callers immediately see partial vs. complete success.

---

## 10. Practical Examples

See [code/01_agent_execution.py](./code/01_agent_execution.py). It runs a 4-step offline batch demonstrating:
1. `s1` (`fetch_profile`): succeeds on attempt 1.
2. `s2` (`sync_metrics`): raises a **transient `TimeoutError`** on attempt 1, **retries and succeeds** on attempt 2.
3. `s1` (`fetch_profile` replay): **skipped** cleanly via the idempotency ledger (`attempts=0`).
4. `s3` (`export_restricted`): raises a **permanent `PermissionError`** and fails fast after **1 attempt** (no wasted retries!).

---

## 11. Expected Output

*(Illustrative output — `langgraph` is not preinstalled in the audit environment; run locally with `langgraph>=1.0.0` to reproduce.)*

```text
s1 | status=succeeded | attempts=1 | detail=profile_ok
s2 | status=succeeded | attempts=2 | detail=metrics_synced
s1 | status=skipped_duplicate | attempts=0 | detail=cached:profile_ok
s3 | status=failed | attempts=1 | detail=PermissionError: forbidden export

Summary: 2 succeeded, 1 skipped_duplicate, 1 failed (partial_success)
All assertions passed.
```

---

## 12. Real-World Applications

- **Automated Billing & Order Ops:** Idempotent refunds, invoice emails, and CRM updates.
- **Data/ETL Agents:** Retrying flaky warehouse queries while isolating bad schemas.
- **DevOps Runbooks:** Executing multi-step remediation plans with clear partial-success reports.
- **Webhook & Queue Workers:** Safely replaying graphs after worker crashes (especially paired with checkpointing in Module 08).

---

## 13. Advantages & Limitations

**Advantages**
- Prevents duplicate side effects on retries/replays.
- Recovers automatically from transient blips without burning LLM tokens.
- Produces auditable step-by-step execution records.

**Limitations**
- In-memory `ledger` dicts only protect within a single run; cross-process durability requires a persistent checkpointer/DB store (Module 08).
- Rollback/compensation logic adds complexity for multi-system writes.

---

## 14. Common Mistakes & Troubleshooting

1. **Retrying permanent errors:** Calling `retry_on=Exception` retries 403/400 errors fruitlessly and delays failure reporting.
2. **Retrying non-idempotent writes without keys:** Risks double emails, double DB inserts, or double charges.
3. **Swallowing exceptions silently:** Always record the exact exception type and message in the ledger.
4. **Using LLM reasoning to retry HTTP 503:** Deterministic Python `RetryPolicy` is faster, cheaper, and safer than asking an LLM to "try again."
5. **No jitter on backoff:** Synchronized retries from parallel workers create thundering herds against recovering APIs.

---

## 15. Best Practices

- Handle **transient retries in Python** (`RetryPolicy`), not in prompts.
- Pass **idempotency keys** into every mutating external API.
- Distinguish `succeeded`, `skipped_duplicate`, and `failed` in structured outputs and metrics.
- Pair `RetryPolicy` with **timeouts** and **circuit breakers** in production.
- Add Saga-style **compensation steps** whenever a partial failure cannot safely be left behind.

---

## 16. Comparison with Related Concepts

| Layer | Responsibility | Tooling |
| :--- | :--- | :--- |
| **Agent Planning (Lesson 06)** | Decide *which* steps to run | Planner / Re-Planner nodes |
| **Agent Execution (this lesson)** | Run steps *safely* (retries, idempotency, isolation) | `RetryPolicy`, idempotency ledger, fault isolation |
| **Tool Error Handling (Lesson 03)** | Feed semantic errors back to LLM | `ToolNode(handle_tool_errors=...)` |
| **Persistence (Module 08)** | Survive crashes across restarts | Checkpointers & Stores |

---

## 17. Key Takeaways

1. Never retry every exception — retry **transient** failures and fail fast on **permanent** ones.
2. Always protect side-effecting steps with **idempotency keys**.
3. Handle transient blips with deterministic Python retries (`RetryPolicy`), reserving LLM re-planning for semantic surprises.
4. Report partial failures explicitly instead of discarding completed work.

---

## 18. Interview Questions & Answers

**Q1: Why should transient HTTP 503 retries live in `RetryPolicy` rather than inside the LLM loop?**
**A:** Asking an LLM to re-emit a tool call adds seconds of latency, costs extra tokens, and introduces non-determinism. `RetryPolicy` retries deterministically with exponential backoff and jitter in milliseconds.

**Q2: What happens if a write step succeeds on the remote server, but the network drops before the response returns?**
**A:** Without an idempotency key, retrying executes the write twice (e.g., double charge). With a deterministic idempotency key stored server-side (and in the execution ledger), the retry safely returns the original result without duplicating the effect.

**Q3: How do you decide whether an error is retryable?**
**A:** Retry transient transport/availability errors (`TimeoutError`, `ConnectionError`, 429, 502/503/504). Do *not* retry client/policy/validation errors (`ValueError`, `PermissionError`, 400, 401, 403, 404).

**Q4: How do you roll back completed writes if step 4 of 5 fails permanently?**
**A:** Implement the Saga pattern: record each completed mutating step alongside its compensating undo action (e.g., `reserve_inventory` ↔ `release_inventory`), and run compensations in reverse order upon terminal failure.

**Q5: What is the difference between a run-scoped ledger dict and a persistent idempotency store?**
**A:** A dict in graph state prevents duplicates within one invocation (and checkpointed retries). A persistent store (Redis/Postgres) additionally prevents duplicates across separate user retries, webhooks, or crashed worker restarts.

---

## 19. Official Documentation & References

- [LangGraph Graph API (`RetryPolicy`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
