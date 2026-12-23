# ⚡ 12 — Advanced LangGraph

> **Module Status:** Complete — All 13 subtopics include comprehensive notes, runnable offline Python examples (`langgraph>=1.0.0`), and curated references.

Master the production internals of LangGraph: the **Pregel bulk-synchronous execution engine**, **multi-mode and custom streaming**, **dynamic routing (`Command` & `Send`)**, **context management and dependency injection (`context_schema` & `Runtime`)**, **custom reducers and `Overwrite`**, **fault tolerance, retries, timeouts, and caching**, **durable execution (`durability` modes, `@entrypoint`, `@task`)**, **background/async execution**, **time-travel debugging**, **concurrency control**, and **advanced state patterns**.

---

## 🎯 Learning Objectives

By completing this module, you will be able to:

1. **Trace the Pregel Runtime:** Explain supersteps, channels, barriers, deterministic ordering, and checkpoint boundaries inside compiled LangGraph graphs.
2. **Stream Real-Time Telemetry:** Combine `values`, `updates`, `messages`, `custom` (`get_stream_writer`), and `debug` stream modes, including subgraph namespacing.
3. **Build Dynamic Control Flow:** Route and mutate state atomically with `Command` and fan out variable-length workloads with `Send` map-reduce patterns.
4. **Engineer Context & Dependencies:** Separate mutable graph state from read-only per-run dependencies (`context_schema`, `Runtime[Context]`) and bound growing message/document contexts.
5. **Design Custom State Semantics:** Author associative/idempotent reducers, selectively bypass them with `Overwrite`, and enforce input/output/private state schemas.
6. **Harden Graphs for Production:** Apply `RetryPolicy`, `CachePolicy`, timeout guards, graceful fallback routing, durable execution modes (`sync`, `async`, `exit`), and idempotent `@task` boundaries.
7. **Operate Long-Running Workflows:** Execute async/background jobs safely, inspect/fork history with time travel, and control fan-out throughput with `max_concurrency`.

---

## 📋 Prerequisites

- Solid grasp of **Python 3.11+**, type hints (`TypedDict`, `Annotated`, `dataclass`), and `asyncio`.
- Completion of core LangGraph modules covering `StateGraph`, nodes, edges, conditional edges, checkpointers (`InMemorySaver`), and RAG patterns ([11 — RAG with LangGraph](../11-rag-with-langgraph/README.md)).
- Local environment with `langgraph>=1.0.0` to run the offline scripts (no LLM API keys or network access are required for any script in this module).

---

## 🗺️ Module Architecture & Concept Map

```mermaid
flowchart TB
    ADV["12 — Advanced LangGraph"]

    subgraph EXEC["Execution & Streaming"]
        T01["01 Runtime & Execution"]
        T02["02 Streaming"]
        T03["03 Dynamic Routing"]
    end

    subgraph CTX["Context & State Engineering"]
        T04["04 Context Management"]
        T05["05 Runtime Context"]
        T06["06 Custom Reducers"]
        T13["13 Advanced State Patterns"]
    end

    subgraph REL["Reliability & Durability"]
        T07["07 Fault Tolerance"]
        T08["08 Retries & Timeouts"]
        T09["09 Durable Execution"]
    end

    subgraph SCALE["Scale, Ops & Debugging"]
        T10["10 Background Execution"]
        T11["11 Time Travel"]
        T12["12 Concurrency"]
    end

    ADV --> EXEC
    ADV --> CTX
    ADV --> REL
    ADV --> SCALE

    T01 --> T02 --> T03
    T04 --> T05 --> T06 --> T13
    T07 --> T08 --> T09
    T09 --> T10
    T09 --> T11
    T03 --> T12
```

---

## 📚 Subtopic Navigation

| # | Subtopic Folder | Primary Focus | Runnable Example |
| :---: | :--- | :--- | :--- |
| 01 | [01-runtime-and-execution/](./01-runtime-and-execution/README.md) | Pregel supersteps, channels, barriers, compilation & execution lifecycle | [`01_runtime_and_execution.py`](./01-runtime-and-execution/code/01_runtime_and_execution.py) |
| 02 | [02-streaming/](./02-streaming/README.md) | `stream_mode`, `get_stream_writer`, multi-mode & subgraph streaming | [`01_streaming.py`](./02-streaming/code/01_streaming.py) |
| 03 | [03-dynamic-routing/](./03-dynamic-routing/README.md) | `Command(goto=..., update=...)`, `Send` map-reduce, parent graph routing | [`01_dynamic_routing.py`](./03-dynamic-routing/code/01_dynamic_routing.py) |
| 04 | [04-context-management/](./04-context-management/README.md) | Sliding windows, token budgeting, summarization & context isolation | [`01_context_management.py`](./04-context-management/code/01_context_management.py) |
| 05 | [05-runtime-context/](./05-runtime-context/README.md) | `context_schema`, `Runtime[Context]`, dependency injection & `store` access | [`01_runtime_context.py`](./05-runtime-context/code/01_runtime_context.py) |
| 06 | [06-custom-reducers/](./06-custom-reducers/README.md) | Associative/idempotent reducers, dedup/merge/top-k & `Overwrite` | [`01_custom_reducers.py`](./06-custom-reducers/code/01_custom_reducers.py) |
| 07 | [07-fault-tolerance/](./07-fault-tolerance/README.md) | Graceful degradation, fallback branches, circuit-breaker patterns & error state | [`01_fault_tolerance.py`](./07-fault-tolerance/code/01_fault_tolerance.py) |
| 08 | [08-retries-and-timeouts/](./08-retries-and-timeouts/README.md) | `RetryPolicy`, `CachePolicy`, backoff/jitter, selective retry & timeout guards | [`01_retries_and_timeouts.py`](./08-retries-and-timeouts/code/01_retries_and_timeouts.py) |
| 09 | [09-durable-execution/](./09-durable-execution/README.md) | `durability` (`sync`/`async`/`exit`), `@entrypoint`, `@task` & idempotency | [`01_durable_execution.py`](./09-durable-execution/code/01_durable_execution.py) |
| 10 | [10-background-execution/](./10-background-execution/README.md) | Async job submission, non-blocking progress tracking & thread isolation | [`01_background_execution.py`](./10-background-execution/code/01_background_execution.py) |
| 11 | [11-time-travel/](./11-time-travel/README.md) | `get_state_history`, checkpoint replay, state forking & `update_state` | [`01_time_travel.py`](./11-time-travel/code/01_time_travel.py) |
| 12 | [12-concurrency/](./12-concurrency/README.md) | Parallel fan-out, `max_concurrency`, race-free reducers & overlapping runs | [`01_concurrency.py`](./12-concurrency/code/01_concurrency.py) |
| 13 | [13-advanced-state-patterns/](./13-advanced-state-patterns/README.md) | `input_schema`/`output_schema`, private state, subgraph mapping & `Overwrite` | [`01_advanced_state_patterns.py`](./13-advanced-state-patterns/code/01_advanced_state_patterns.py) |

---

## 🧭 Recommended Learning Sequence

1. **Foundations of the Engine (01 → 03):** Start with how Pregel schedules supersteps (`01`), observe live execution with streaming (`02`), and replace static edges with `Command`/`Send` (`03`).
2. **State & Context Mastery (04 → 06 → 13):** Keep prompts bounded (`04`), inject per-run dependencies cleanly (`05`), design conflict-free reducers (`06`), and finish with multi-schema encapsulation (`13`).
3. **Production Resilience (07 → 09):** Combine fallback routing (`07`), `RetryPolicy`/`CachePolicy`/timeouts (`08`), and durable checkpointing + `@task` idempotency (`09`).
4. **Scale & Operations (10 → 12):** Run non-blocking async workflows (`10`), debug and fork historical runs (`11`), and tune throughput safely with `max_concurrency` (`12`).

---

## ✅ Outcomes

After completing all 13 subtopics, you will have production-grade templates for:

- Deterministic, inspectable state machines built on LangGraph `>=1.0.0`.
- Real-time custom event streaming for responsive UIs and observability pipelines.
- Fault-tolerant, cached, idempotent workflows resilient to transient failures and crashes.
- Safe concurrency, background job coordination, and reproducible time-travel debugging.

---

## 📖 Official Documentation & Links

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Graph API Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Streaming Guide](https://docs.langchain.com/oss/python/langgraph/streaming)
- [Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)
- [Durable Execution Guide](https://docs.langchain.com/oss/python/langgraph/durable-execution)
- [Time Travel Guide](https://docs.langchain.com/oss/python/langgraph/use-time-travel)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

---

[← Previous: 11 — RAG with LangGraph](../11-rag-with-langgraph/README.md) • [Next: 13 — LangGraph Deployment →](../13-langgraph-deployment/README.md)
