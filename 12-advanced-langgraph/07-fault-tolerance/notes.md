# Notes — Fault Tolerance

> Module: **12 — Advanced LangGraph** | Subtopic: **07 — Fault Tolerance**

---

## 1. Introduction

In naive LLM demos, one failed API call crashes the whole process and discards every completed step. In production, agents orchestrate databases, web APIs, vector stores, and multiple LLMs—any of which can return HTTP 500, stall, or produce invalid JSON. **Fault tolerance** is the discipline of anticipating failures at the node and graph level so workflows degrade gracefully, isolate blast radius, and resume cleanly without losing completed work.

## 2. What Is the Concept

LangGraph supports fault tolerance across **four complementary layers**:

1. **Transient Retries (`RetryPolicy`):** Automatically re-execute flaky nodes on network blips or 429s (covered in depth in [08 — Retries and Timeouts](../08-retries-and-timeouts/README.md)).
2. **Domain Fallback Routing (`Command`):** Catch *expected* external errors inside a node, record structured error context in state, and route to a secondary provider, cached response, or human review node.
3. **Circuit Breakers & Bulkheads:** Track consecutive failures to short-circuit unhealthy dependencies immediately rather than cascading latency across the whole system.
4. **Checkpoint-Backed Partial Recovery:** When an unhandled exception *does* occur, LangGraph preserves completed sibling task writes on the checkpointer so resuming the `thread_id` avoids redoing succeeded nodes.

## 3. Why It Is Important

- **Higher Availability:** Serving a cached or secondary-source answer beats returning a 500 error to users.
- **Controlled Blast Radius:** A failing enrichment service won't stall core billing or triage paths.
- **Faster Incident Debugging:** Recording typed errors (`node`, `code`, `message`, `degraded=True`) in state makes post-mortems trivial.
- **Zero Lost Work:** Checkpointed supersteps mean crashes never force an entire 15-step workflow to restart from step 0.

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **Graceful Degradation** | Delivering a reduced but valid result (e.g., cached summary or secondary provider) instead of failing hard. |
| **Fallback Branch** | An explicit graph node executed when a primary node records an expected failure. |
| **Circuit Breaker** | Guard preventing repeated calls to a known-failing dependency (`closed → open → half-open`). |
| **Degraded Mode Flag** | Explicit boolean/metadata in state (`degraded: True`, `source: "cache"`) surfaced downstream and in UI. |
| **Pending Writes** | Writes from succeeded parallel nodes persisted by a checkpointer even if a sibling node raises in the same superstep. |
| **Fail Fast vs. Fail Soft** | Fail fast bubbles programmer bugs (`TypeError`, `KeyError`) immediately; fail soft catches expected operational errors for fallback handling. |

## 5. How It Works Internally

1. **When a node catches an expected error** (e.g., `ConnectionError`, `TimeoutError`, rate limit after retries exhausted), it returns `Command(update={"errors": [...], "degraded": True}, goto="fallback_node")`. Because it returned normally, Pregel commits the update cleanly and transitions to `fallback_node` in the next superstep.
2. **When a node raises an unhandled exception** (e.g., `ValueError`, assertion bug, exhausted `RetryPolicy`), Pregel aborts the current superstep, does *not* advance to downstream nodes, and—when a checkpointer is attached—records any **pending writes** from sibling tasks that *already succeeded* in that same superstep.
3. **Re-invocation for recovery:** Calling `graph.invoke(None, config)` on that same `thread_id` reloads the checkpoint, skips already-recorded sibling tasks whose writes were persisted, and re-runs only the failed task(s).

> **Rule of Thumb:** Catch *operational/external* failures you have a real recovery path for; **let programming bugs bubble up** so alerts fire immediately.

## 6. Architecture & Execution Flow

```mermaid
flowchart TB
    START_IN(["START"]) --> CB{"Circuit Breaker\nopen?"}
    CB -- "Yes (fast fail)" --> FALL["fallback_cache_node\ndegraded=True"]
    CB -- No --> PRIM["primary_service_node"]
    PRIM -- "Success" --> OK["finalize_node\ndegraded=False"]
    PRIM -- "Expected Error\nCommand(goto='fallback')" --> FALL
    FALL --> CHECK_FALL{"Fallback\nHealthy?"}
    CHECK_FALL -- Yes --> OK
    CHECK_FALL -- No --> ESC["human_escalation_node\nstatus='needs_review'"]
    OK --> END_OUT(["END"])
    ESC --> END_OUT
```

## 7. Important APIs, Classes, Methods & Parameters

- **`Command(update=..., goto=...)`**: Atomically records structured error details and jumps to a fallback or escalation node.
- **`Annotated[list[dict], operator.add]`**: Safely collects errors across parallel branches without `InvalidUpdateError`.
- **`InMemorySaver` / persistent checkpointer**: Saves completed step and sibling pending writes so `graph.invoke(None, config)` resumes from the failure point.
- **`RetryPolicy`** (`langgraph.types`): First line of defense for transient errors before entering a graph-level fallback node.
- **`interrupt(...)`** (`langgraph.types`): Escalates unrecoverable domain failures to a human operator while holding full checkpointed state.

## 8. Syntax & Code Explanations

```python
from typing import Annotated, Literal, TypedDict
import operator
from langgraph.types import Command

class FaultState(TypedDict):
    query: str
    answer: str
    source: str
    degraded: bool
    errors: Annotated[list[str], operator.add]

def call_primary(state: FaultState) -> Command[Literal["finalize", "fallback"]]:
    try:
        # Operational call that may fail after retries are exhausted
        data = fetch_primary(state["query"])
        return Command(update={"answer": data, "source": "primary", "degraded": False}, goto="finalize")
    except RuntimeError as exc:
        # Fail soft ONLY for expected operational errors; record context explicitly
        return Command(
            update={"errors": [f"primary:{exc}"], "degraded": True},
            goto="fallback",
        )
```

- Notice `except RuntimeError`—not a bare `except Exception` hiding `KeyError`/`TypeError` bugs.
- Every fallback marks `degraded=True` and appends to `errors`, ensuring downstream telemetry and end users know the result came from a backup path.

## 9. Step-by-Step Implementation

1. Classify every external node call into **transient** (retry), **expected outage** (fallback), or **bug** (let raise).
2. Add structured `errors: Annotated[list[str], operator.add]`, `source: str`, and `degraded: bool` fields to state.
3. Wrap external boundaries in narrow `try/except` blocks returning `Command(update=..., goto="fallback")`.
4. Add a lightweight circuit breaker (tracking `failures`, `threshold`, `opened_at`) in a shared runtime dependency (`context_schema`) so repeated calls skip unhealthy upstreams immediately.
5. Attach a checkpointer so unexpected crashes preserve succeeded sibling tasks for `invoke(None, config)` recovery.
6. Route unrecoverable double failures (both primary and fallback failed) to an explicit escalation state rather than returning empty strings silently.

## 10. Practical Examples

See the complete offline runnable script at [`code/01_fault_tolerance.py`](./code/01_fault_tolerance.py), which demonstrates:

1. A **primary → cache fallback → human escalation** chain using `Command`.
2. An in-memory **circuit breaker** injected via `context_schema` + `Runtime` that flips open after consecutive failures and short-circuits subsequent requests immediately.
3. Checkpoint preservation verifying that completed state survives an unhandled node exception.

## 11. Expected Output

> **Note:** Output below is **illustrative** (`langgraph` is not preinstalled in this audit environment).

```text
=== 1. Healthy Primary Run ===
source=primary | degraded=False | errors=[]

=== 2. Primary Outage -> Fallback & Circuit Breaker Trip ===
Run 1: source=cache_fallback | degraded=True | cb_state=closed (failures=1)
Run 2: source=cache_fallback | degraded=True | cb_state=open (failures=2)
Run 3 (short-circuited): source=cache_fallback | primary_calls=2

=== 3. Double Outage -> Escalation ===
status=escalated | errors=['primary:upstream down', 'fallback:cache miss']
All fault tolerance assertions passed.
```

## 12. Real-World Applications

- **Multi-Provider LLM Failover:** Automatically route from a primary model provider to a secondary provider during HTTP 5xx/outages while flagging `degraded=True`.
- **Search / RAG Resilience:** Fall back from live semantic search to keyword/cached index if the vector database times out.
- **Enterprise Ticketing Escalation:** When automated validation and fallback heuristics both fail, pause via `interrupt` or route to a human review queue.
- **Batch Document Processing:** Isolate per-document failures inside `Send` workers so 99 healthy documents finish even if 1 PDF is corrupt.

## 13. Advantages & Limitations

**Advantages**
- Eliminates brittle single-point-of-failure pipelines.
- Preserves observability (`errors`, `source`, `degraded`) rather than silently hiding failures.
- Protects healthy upstreams and cuts tail latency when circuit breakers open.

**Limitations**
- Fallback paths are extra code that must be tested—otherwise fallbacks rot silently.
- Overly broad `except Exception` blocks mask genuine bugs and delay incident detection.
- Serving stale/degraded answers requires product approval in high-stakes domains (finance, healthcare).

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Bare `except Exception: return {"answer": ""}` | Silent hallucinations and invisible outages | Narrow exception types, log structured errors, set `degraded=True`. |
| Returning `fallback` without updating `degraded` flag | Metrics claim 100% healthy while serving stale cache | Track `source` and `degraded` explicitly in state. |
| Storing live circuit breaker state only in per-thread graph state | Every new user still hits the broken service | Hold shared circuit-breaker state in an external store or injected service via `runtime.context`. |
| Retrying forever with no escalation exit | Hits `GraphRecursionError` | Bound fallback hops and route to `escalation` or `END`. |
| Testing only happy paths | Fallback node crashes with `KeyError` during first real outage | Write deterministic fault-injection unit tests in CI. |

## 15. Best Practices

- **Catch narrowly, record loudly, degrade explicitly.**
- **Pair `RetryPolicy` (transient) with `Command` fallback (sustained outage).**
- **Test every failure branch offline** using injected fakes or fault flags.
- **Surface `degraded` and `errors`** to logs, metrics, and calling APIs.
- **Never swallow programming errors** (`TypeError`, `KeyError`, `AssertionError`).

## 16. Comparison with Related Concepts

| Mechanism | Handles | Scope | Best For |
| :--- | :--- | :--- | :--- |
| `RetryPolicy` | Transient errors (429, blip) | Single node | Flaky network/LLM calls |
| Timeout guard | Hanging calls | Single node / future | Bounding tail latency |
| Fallback routing (`Command`) | Exhausted/expected outages | Graph topology | Secondary provider, cache, escalation |
| Circuit breaker | Sustained upstream failure | Cross-request service | Avoiding cascading timeouts |
| Checkpointer recovery | Process crash / unhandled error | Thread lineage | Resuming without redoing completed nodes |

## 17. Key Takeaways

1. Fault tolerance requires separating **transient retries**, **expected fallbacks**, and **fatal bugs**.
2. Record structured errors (`errors`, `source`, `degraded`) whenever degrading to a fallback path.
3. Inject shared **circuit-breaker** instances via `context_schema` / `Runtime`—don't keep them in per-thread state.
4. Checkpointers persist sibling pending writes, enabling `invoke(None, config)` recovery after crashes.
5. Always exercise fallback and double-failure branches in automated tests.

## 18. Interview Questions & Answers

1. **Q: Why is catching `except Exception: return {}` dangerous in a LangGraph node?**
   **A:** It masks programmer bugs (like `KeyError` or bad schemas), prevents `RetryPolicy` from knowing the node failed, suppresses alerting, and feeds missing/stale state to downstream nodes silently.

2. **Q: Where should a circuit breaker live in a multi-tenant LangGraph app?**
   **A:** Outside individual thread state—e.g., inside a shared dependency injected via `runtime.context` (backed by Redis or in-process service state per upstream)—so failures observed by Thread A immediately protect Thread B.

3. **Q: What happens to sibling nodes' writes if one parallel node raises an unhandled exception?**
   **A:** When a checkpointer is attached, Pregel saves the succeeded siblings' outputs as pending writes. Re-invoking `graph.invoke(None, config)` on the same thread avoids re-running the succeeded siblings and resumes from the failed task.

4. **Q: How do retries and fallback routing work together?**
   **A:** Configure `RetryPolicy` on the node for short-lived transient failures (network blips, 429s). Only after retries fail—or immediately for permanent errors like auth failure or invalid response—transition to a fallback branch via `Command` (or a dedicated catch wrapper).

5. **Q: How should a graph behave when *both* primary and fallback providers fail?**
   **A:** Avoid returning fabricated empty outputs. Record both errors explicitly and route to a terminal escalation state (`status="escalated"` or human-in-the-loop `interrupt`) so operators or callers handle the outage transparently.

## 19. Official Documentation & References

- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution)
- [Use Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
