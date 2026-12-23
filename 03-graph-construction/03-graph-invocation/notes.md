# Notes — 03: Graph Invocation

> **Module:** 03 — Graph Construction · **LangGraph Target:** `>=1.0.0`
>
> Master every execution interface exposed by `CompiledStateGraph`—`invoke()`, `ainvoke()`, `batch()`, `abatch()`, `stream()`, and `astream()`—along with `stream_mode` options, concurrency controls, and `RunnableConfig`.

---

## 1. Introduction

Once a `StateGraph` is compiled into a `CompiledStateGraph`, how you *execute* it determines latency, memory footprint, UI responsiveness, and throughput. A CLI script might only need `.invoke()`. A FastAPI backend serving thousands of concurrent users needs `.ainvoke()` or `.astream()`. An offline evaluation job scoring 500 prompts benefits from `.batch(..., config={"max_concurrency": 8})`.

Mastering all six execution methods—and especially the distinction between `stream_mode="updates"` and `stream_mode="values"`—unlocks responsive real-time applications and effortless step-by-step debugging.

---

## 2. What is the Concept?

A `CompiledStateGraph` implements the **Runnable execution protocol** with three execution shapes across synchronous and asynchronous variants:

| Shape | Sync Method | Async Method | Return Value |
| :--- | :--- | :--- | :--- |
| **Single Run** | `invoke(input, config, context)` | `ainvoke(input, config, context)` | Final merged state (or `output_schema` subset) |
| **Batch Run** | `batch(inputs, config, return_exceptions)` | `abatch(inputs, config, return_exceptions)` | `list` of final states in the **exact input order** |
| **Streaming Run** | `stream(input, config, stream_mode, ...)` | `astream(input, config, stream_mode, ...)` | Iterator / AsyncIterator of step chunks |

---

## 3. Why It Is Important

- **Right Tool for the Workload:** Using synchronous `invoke()` inside an `async def` FastAPI endpoint blocks the entire event loop; using `ainvoke()` keeps concurrency high.
- **Perceived Latency (UX):** Streaming partial updates (`updates`), LLM tokens (`messages`), or custom progress (`custom`) makes multi-second AI workflows feel instantaneous.
- **Safe Parallel Throughput:** `batch()` / `abatch()` with `max_concurrency` protects downstream rate-limited APIs while running independent inputs concurrently.
- **Debugging Visibility:** Watching per-node deltas via `stream_mode="updates"` pinpoints exactly which node introduced a bad value.
- **Operational Guardrails:** `RunnableConfig` lets you set `recursion_limit`, tracing tags, metadata, and checkpointer `thread_id` without modifying graph topology.

---

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`invoke` / `ainvoke`** | Runs the graph to completion and returns the final output dictionary. |
| **`batch` / `abatch`** | Executes a list of independent inputs concurrently (thread pool for sync, asyncio tasks for async) and returns results in original input order. |
| **`stream` / `astream`** | Yields incremental events as super-steps execute. |
| **`stream_mode="updates"`** | Yields `{node_name: partial_state_delta}` for each node as it finishes. Minimal payload. |
| **`stream_mode="values"`** | Yields the **complete merged state snapshot** initially and after each super-step. |
| **`stream_mode="messages"`** | Streams LLM message tokens `(message_chunk, metadata)` from model calls inside nodes. |
| **`stream_mode="custom"`** | Streams arbitrary user-defined payloads emitted via `get_stream_writer()`. |
| **`stream_mode="debug"`** | Emits detailed Pregel task start/result events with timestamps for deep diagnostics. |
| **Multi-Mode Streaming** | Passing a list such as `stream_mode=["updates", "values"]` yields `(mode, chunk)` tuples. |
| **`RunnableConfig`** | Execution metadata dict holding `configurable`, `max_concurrency`, `recursion_limit`, `callbacks`, `tags`, `metadata`. |
| **`recursion_limit`** | Maximum number of super-steps allowed per run before raising `GraphRecursionError` (default `25`). |

---

## 5. How It Works Internally

Under the hood, **every** execution method funnels through LangGraph's Pregel loop (`Pregel.stream` / `Pregel.astream`):

1. **Initialization:** Input is validated against `input_schema`, optional checkpoint state is loaded for `config["configurable"]["thread_id"]`, and initial input updates are written to channels.
2. **Super-Step Loop:**
   - Scheduler selects runnable tasks (nodes whose trigger edges fired).
   - Tasks execute concurrently (sync thread executor or `asyncio.gather`).
   - Channel reducers commit all task updates atomically.
   - If `stream` / `astream` is active, enabled stream listeners immediately emit events (`updates`, `values`, `messages`, `custom`, `debug`) *before* starting the next super-step.
   - Step counter increments; if it exceeds `recursion_limit`, `GraphRecursionError` is raised.
3. **Finalization:**
   - `invoke()` / `ainvoke()` internally consume the stream and return only the final state value (filtered by `output_schema` if declared).
   - `batch()` submits each input independently to `invoke()` across a thread pool bounded by `config["max_concurrency"]`. `abatch()` does the same with an asyncio semaphore.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    INPUT["Caller Input + config + context"] --> ENTRY{"Execution Method"}

    ENTRY -->|"invoke / ainvoke"| LOOP["Pregel Super-Step Engine"]
    ENTRY -->|"batch / abatch\n(max_concurrency)"| POOL["Bounded Worker Pool"] --> LOOP
    ENTRY -->|"stream / astream"| LOOP

    LOOP --> N1["square\n{n: 36}"]
    N1 --> N2["tag\n{label: '36 (even)'}"]
    N2 --> END((END))

    N1 -.->|"updates"| U1["{'square': {'n': 36}}"]
    N2 -.->|"updates"| U2["{'tag': {'label': '36 (even)'}}"]
    END -.->|"values"| VOUT["Final Snapshot:\n{'n': 36, 'label': '36 (even)'}"]

    classDef mode fill:#eef2ff,stroke:#4f46e5,stroke-width:1.5px,color:#1e1b4b
    classDef emit fill:#ecfdf5,stroke:#059669,stroke-width:1.5px,color:#064e3b
    class ENTRY mode
    class U1,U2,VOUT emit
```

---

## 7. Important APIs, Classes, Methods & Parameters

### Single Execution
```python
app.invoke(input, config=None, *, context=None, durability=None)
await app.ainvoke(input, config=None, *, context=None, durability=None)
```

### Batch Execution
```python
app.batch(inputs, config=None, *, return_exceptions=False)
await app.abatch(inputs, config=None, *, return_exceptions=False)
```
- `config`: Single `RunnableConfig` applied to all items (e.g., `{"max_concurrency": 4}`), or a list of per-item configs.
- `return_exceptions=True`: Captures failures as `Exception` instances inside the returned list instead of aborting the entire batch.

### Streaming Execution
```python
app.stream(
    input,
    config=None,
    *,
    context=None,
    stream_mode="updates",   # str | list[str]: values, updates, messages, custom, debug
    subgraphs=False,         # True emits (namespace, chunk) including nested subgraphs
    print_mode=(),
)
async for chunk in app.astream(...): ...
```

### Common `RunnableConfig` Keys
```python
config = {
    "configurable": {"thread_id": "user-123-session-1"},
    "max_concurrency": 4,       # batch/abatch or concurrent tasks
    "recursion_limit": 25,      # guard against infinite cycles
    "tags": ["prod", "v1"],     # tracing filter tags
    "metadata": {"env": "staging"},
}
```

### Custom Stream Writer (`langgraph>=1.0.0`)
```python
from langgraph.config import get_stream_writer

def my_node(state):
    writer = get_stream_writer()
    writer({"status": "working", "progress": 50})
    return {"done": True}
```

---

## 8. Syntax & Code Explanations

From [01_invocation_modes.py](./code/01_invocation_modes.py):

```python
for chunk in app.stream({"n": 6, "label": ""}, stream_mode="updates"):
    print(chunk)

for snapshot in app.stream({"n": 6, "label": ""}, stream_mode="values"):
    print(snapshot)
```

- **`updates` emits 2 chunks** for a 2-node linear graph:
  1. `{'square': {'n': 36}}` — *only* the node name and the keys it returned.
  2. `{'tag': {'label': '36 (even)'}}` — *only* the delta produced by `tag`.
- **`values` emits 3 snapshots**:
  1. Initial input state `{'n': 6, 'label': ''}` before step 1.
  2. Full state after step 1 `{'n': 36, 'label': ''}`.
  3. Full state after step 2 `{'n': 36, 'label': '36 (even)'}`.
- **Why `asyncio.run(main())`?** `ainvoke()`, `abatch()`, and `astream()` are coroutines / async generators that must run inside an active event loop.

---

## 9. Step-by-Step Implementation

1. **Choose sync vs. async** based on your host application (CLI/scripts → sync; FastAPI/aiohttp/Streamlit async → async).
2. **Select the execution shape:**
   - Need only the final answer? Use `invoke()` / `ainvoke()`.
   - Running an evaluation suite or bulk pipeline? Use `batch()` / `abatch()` with `max_concurrency`.
   - Need live progress, token streaming, or debugging? Use `stream()` / `astream()`.
3. **Pick explicit `stream_mode`:** Always pass `stream_mode="updates"`, `"values"`, `"messages"`, or a list like `["updates", "custom"]`.
4. **Configure guardrails:** Set `recursion_limit` for cyclic graphs and `max_concurrency` for batched calls hitting external APIs.
5. **Handle failures gracefully:** Use `return_exceptions=True` in batches when one bad input shouldn't poison the entire job.

---

## 10. Practical Examples (`langgraph>=1.0.0`)

### Example A — Side-by-Side Modes (from repo code)

See [01_invocation_modes.py](./code/01_invocation_modes.py).

### Example B — Multi-Mode Streaming & Bounded `abatch()`

```python
import asyncio
from langgraph.config import get_stream_writer

async def run_streaming_and_batch(app) -> None:
    # Multi-mode streaming returns (mode, chunk) tuples
    async for mode, chunk in app.astream(
        {"n": 6, "label": ""},
        config={"recursion_limit": 10, "tags": ["demo"]},
        stream_mode=["updates", "values"],
    ):
        print(f"[{mode}] -> {chunk}")

    # Bounded async batch with fault isolation
    results = await app.abatch(
        [{"n": 2, "label": ""}, {"n": 3, "label": ""}, {"n": 4, "label": ""}],
        config={"max_concurrency": 2},
        return_exceptions=True,
    )
    for item in results:
        if isinstance(item, Exception):
            print(f"Item failed: {item}")
        else:
            print(f"Item succeeded: {item}")
```

---

## 11. Expected Output

> **Note:** Outputs below are **illustrative** because `langgraph` is not preinstalled in this static audit environment. Run locally with `langgraph>=1.0.0` to verify.

Running `python 03-graph-construction/03-graph-invocation/code/01_invocation_modes.py`:

```text
=== invoke() ===
{'n': 16, 'label': '16 (even)'}

=== batch() ===
[{'n': 4, 'label': '4 (even)'}, {'n': 9, 'label': '9 (odd)'}, {'n': 25, 'label': '25 (odd)'}]

=== stream(stream_mode='updates') ===
{'square': {'n': 36}}
{'tag': {'label': '36 (even)'}}

=== stream(stream_mode='values') ===
{'n': 6, 'label': ''}
{'n': 36, 'label': ''}
{'n': 36, 'label': '36 (even)'}

=== ainvoke() ===
{'n': 49, 'label': '49 (odd)'}
```

---

## 12. Real-World Applications

- **Real-Time Chat UIs (SSE / WebSockets):** Stream `["updates", "messages"]` so the UI shows live LLM tokens alongside structured node-completion badges ("Searching docs…", "Drafting answer…").
- **Offline LLM Evaluation Pipelines:** Score hundreds of golden test cases with `abatch(..., config={"max_concurrency": 5}, return_exceptions=True)`.
- **Long-Running Research Workflows:** Emit progress percentages (`{"pct": 40, "stage": "scraping"}`) using `get_stream_writer()` and `stream_mode="custom"`.
- **Unit & Integration Tests:** Use fast synchronous `invoke()` for final-state assertions and `stream(stream_mode="updates")` to assert exact node execution sequences.

---

## 13. Advantages & Limitations

**Advantages**
- Uniform interface across sync, async, batch, and streaming modes.
- Low-overhead incremental observability via `updates` mode.
- Multi-mode streaming avoids running the graph twice to get both deltas and snapshots (or tokens and progress).
- `batch()` / `abatch()` automatically preserves input order.

**Limitations**
- Sync `batch()` uses threads, which won't speed up CPU-bound pure-Python work due to the GIL (great for I/O-bound LLM/API calls though).
- `stream_mode="values"` serializes and copies the entire state after every super-step—expensive when state holds large documents or binary blobs.
- Calling `invoke()` on a graph with blocking sync I/O inside an async event loop stalls other concurrent requests.

---

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom / Error | Fix |
| :--- | :--- | :--- |
| Calling `app.invoke()` inside `async def` route | Event loop freezes under load | Switch nodes to `async def` and call `await app.ainvoke()` / `app.astream()`. |
| Passing `max_concurrency` as a top-level kwarg | `TypeError` or ignored parameter | Pass inside `config={"max_concurrency": 2}`. |
| Streaming a large state with `stream_mode="values"` | High memory / slow SSE throughput | Switch to `stream_mode="updates"` so only diffs are emitted. |
| Forgetting to unpack `(mode, chunk)` with list `stream_mode` | Code expects a dict and crashes on tuple | Use `for mode, chunk in app.stream(..., stream_mode=[...])`. |
| Unbounded `batch()` against rate-limited LLM API | `429 Too Many Requests` storms | Throttle with `config={"max_concurrency": N}` and `RetryPolicy`. |
| Putting non-serializable clients in `config["configurable"]` | Breaks checkpoint/tracing serialization | Use `context_schema` + `context=...` (LangGraph `>=1.0.0`). |

---

## 15. Best Practices

1. **Always specify `stream_mode` explicitly**—do not rely on defaults.
2. **Prefer `stream_mode="updates"`** for UI status bars and debugging; reserve `"values"` for small states or snapshot UIs.
3. **Bound every `batch()` / `abatch()` call** with `max_concurrency` matching downstream API quotas.
4. **Use `return_exceptions=True`** in offline evals so a single transient error doesn't discard 99 successful results.
5. **Pass `recursion_limit` explicitly** on any graph containing cycles or retry loops.
6. **Keep `config["configurable"]` strictly JSON-serializable** (e.g., `thread_id`, `checkpoint_ns`).

---

## 16. Comparison with Related Concepts

| Method / Mode | Latency to First Output | Memory / Payload Size | Best Use Case |
| :--- | :--- | :--- | :--- |
| `invoke()` / `ainvoke()` | Full run duration | Small (final state only) | APIs returning a single JSON payload, tests |
| `batch()` / `abatch()` | Full batch duration | Proportional to input count | Evals, backfills, bulk document processing |
| `stream(stream_mode="updates")` | After 1st node completes | Minimal (deltas only) | Progress indicators, step traces, debugging |
| `stream(stream_mode="values")` | Immediate (initial state) | Larger (full state per step) | Time-travel inspection, small state dashboards |
| `stream(stream_mode="messages")` | Token-by-token | Tiny chunks | Conversational AI chat UX |
| `stream(stream_mode="custom")` | Whenever node calls writer | User-defined | Custom progress bars, intermediate logs |

---

## 17. Key Takeaways

- Compiled graphs support 6 core execution methods: **`invoke`/`ainvoke`**, **`batch`/`abatch`**, and **`stream`/`astream`**.
- **`updates`** emits minimal `{node_name: delta}` dicts; **`values`** emits full state snapshots (including the initial state before step 1).
- Passing a list like `stream_mode=["updates", "values"]` yields **`(mode, chunk)`** tuples in a single run.
- Always tune batch runs via **`config={"max_concurrency": N}`** and consider **`return_exceptions=True`**.
- Use **`get_stream_writer()`** with `stream_mode="custom"` for clean, structured progress streaming in LangGraph `>=1.0.0`.

---

## 18. Interview Questions & Answers

**Q1. What is the exact difference between `stream_mode="updates"` and `stream_mode="values"`?**
> `"updates"` emits only the delta dictionary returned by each node, keyed by node name (`{"square": {"n": 36}}`). `"values"` emits the entire merged state snapshot initially before the first step and after every completed super-step. `"updates"` is far lighter in bandwidth and easier for debugging which node mutated a field.

**Q2. If you run `app.stream(inp, stream_mode=["updates", "values"])`, what shape is each yielded item?**
> A 2-tuple `(mode, chunk)`, where `mode` is the string name of the stream mode (`"updates"` or `"values"`) and `chunk` is the corresponding payload. If you also enable `subgraphs=True`, it emits `(namespace, mode, chunk)`.

**Q3. Does `app.batch()` return results in completion order or input order?**
> Input order. Even if item #3 finishes faster than item #1, LangGraph maps results back to the original input list order so callers can safely `zip(inputs, results)`.

**Q4. How do you prevent a single failing item from crashing an entire 100-item `abatch()` job?**
> Pass `return_exceptions=True` to `abatch(...)`. Failed items are returned as `Exception` objects in their corresponding positions, allowing you to log/retry only the failures while keeping the 99 successful outputs.

**Q5. How do you emit custom progress events (like `"Downloaded 3/10 PDFs"`) from inside a LangGraph node?**
> Call `writer = get_stream_writer()` (from `langgraph.config`) inside the node and invoke `writer({"done": 3, "total": 10})`, then run the graph with `stream_mode="custom"` (or `["updates", "custom"]`). When invoked via `invoke()`, the writer is safely a no-op.

**Q6. What happens if a cyclic graph hits its `recursion_limit`, and how do you configure it?**
> LangGraph aborts execution and raises `GraphRecursionError` to prevent runaway infinite loops and token spend. You adjust it per run via `config={"recursion_limit": 50}` (default is 25 super-steps).

---

## 19. Official Documentation & References

- [LangGraph Streaming Guide](https://docs.langchain.com/oss/python/langgraph/streaming)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Graph API Overview](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
