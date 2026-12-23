# Notes — Streaming

> Module: **12 — Advanced LangGraph** | Subtopic: **02 — Streaming**

---

## 1. Introduction

Agent workflows routinely take seconds to minutes because they chain retrieval, tool calls, reasoning loops, and human checks. Waiting for `graph.invoke()` to return a final dictionary creates poor user experience and hides what is happening internally. LangGraph treats **streaming as a first-class runtime primitive**: the same Pregel engine that runs your graph emits structured events at every node transition, LLM token, and custom checkpoint inside your Python code.

## 2. What Is the Concept

LangGraph streaming delivers incremental outputs over a Python iterator (`graph.stream(...)`) or async iterator (`graph.astream(...)`) governed by one or more **`stream_mode`** values:

- **`"values"`** — Full state snapshot after each superstep.
- **`"updates"`** — Only the `{node_name: delta}` state updates emitted by nodes as they finish.
- **`"messages"`** — Token-by-token LLM output tuples `(AIMessageChunk, metadata)` from LangChain chat models invoked inside nodes.
- **`"custom"`** — Arbitrary JSON-serializable payloads pushed manually via `get_stream_writer()` (or `runtime.stream_writer`).
- **`"debug"`** — Detailed internal task start/result and checkpoint records.

## 3. Why It Is Important

- **Perceived Latency:** Users see progress updates and tokens immediately instead of staring at a blank screen.
- **Separation of Concerns:** UI events (progress bars, citations, step badges) travel over the `"custom"` stream without polluting persisted graph state.
- **Live Observability:** `"updates"` and `"debug"` let backend pipelines log step timings, branch paths, and tool errors as they happen.
- **Composability:** `subgraphs=True` lets a top-level Server-Sent Events (SSE) handler observe nested specialist agents without manually wiring callbacks.

## 4. Core Concepts & Terminology

| Term | Description |
| :--- | :--- |
| **`stream_mode`** | Single string or list of modes passed to `.stream()` / `.astream()`. |
| **`get_stream_writer()`** | Helper in `langgraph.config` returning a callable `StreamWriter` bound to the active node/tool. |
| **Multi-mode streaming** | Passing a list (e.g., `["updates", "custom"]`); yields `(mode, payload)` tuples by default. |
| **Namespace tuple (`ns`)** | With `subgraphs=True`, identifies the parent→child path (e.g., `()` for root, `("worker:uuid",)` for a subgraph). |
| **Token streaming** | Captured automatically in `"messages"` mode via callback propagation to LangChain chat models. |

## 5. How It Works Internally

During graph execution, the Pregel engine attaches a stream queue to the active execution context:

1. **Per-step snapshots (`values` / `updates`):** As each node completes, its partial return dict is emitted to the `"updates"` channel; once the superstep barrier commits, the full merged state is emitted to `"values"`.
2. **Custom payloads (`custom`):** Calling `writer(payload)` inside a node (or inside a nested tool invoked during that node) pushes directly to the active stream queue via Python `contextvars`—bypassing the superstep barrier so users receive progress **immediately** while the node is still executing.
3. **LLM tokens (`messages`):** LangGraph injects a callback handler into the node's runnable context, intercepting `on_llm_new_token` events and yielding `(chunk, metadata)` pairs where `metadata["langgraph_node"]` identifies the emitting node.
4. **Subgraph propagation:** When `subgraphs=True`, child graphs inherit the parent's stream queue wrapped with their namespace prefix `tuple[str, ...]`.
5. **Fallback safety:** Calling `get_stream_writer()` outside a streaming run (e.g., during `invoke()` or unit tests) returns a safe no-op writer rather than crashing your node logic.

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    subgraph NODE["Inside Node Execution"]
        W["get_stream_writer()(payload)"]
        LLM["LLM / Tool Execution"]
        RET["return partial_state_dict"]
    end

    W -- "immediate push" --> Q["Runtime Stream Queue"]
    LLM -- "tokens + metadata" --> Q
    RET -- "node complete" --> UPD["updates mode"]
    RET --> BARRIER["Superstep Barrier"]
    BARRIER -- "full snapshot" --> VAL["values mode"]
    UPD --> Q
    VAL --> Q
    Q --> OUT(["Consumer: for mode, chunk in graph.stream(...)"])
```

## 7. Important APIs, Classes, Methods & Parameters

- **`graph.stream(input, config=None, *, stream_mode="updates", subgraphs=False, context=None, durability=None)`**
- **`graph.astream(...)`**: Async counterpart returning an `AsyncIterator`.
- **Single mode output shape**: Yields raw `chunk` directly (e.g., state dict for `"values"`, `{node: delta}` for `"updates"`, user payload for `"custom"`).
- **List of modes output shape** (default stream format): Yields `(mode, chunk)` tuples.
- **With `subgraphs=True`**:
  - Single mode → `(namespace, chunk)`
  - List of modes → `(namespace, mode, chunk)`
- **`version="v2"`** (modern 1.x envelope option): Yields structured dicts `{"type": mode, "ns": namespace, "data": chunk}` for uniform schema handling in API gateways.
- **`from langgraph.config import get_stream_writer`**: Returns `StreamWriter` (`Callable[[Any], None]`).
- **`runtime.stream_writer`**: Equivalent writer attribute exposed when a node accepts `runtime: Runtime[Context]`.

## 8. Syntax & Code Explanations

```python
from langgraph.config import get_stream_writer

def process_documents(state: dict) -> dict:
    # Works safely even when called via invoke() (no-op writer).
    writer = get_stream_writer()
    docs = state["docs"]
    processed = []
    for idx, doc in enumerate(docs, start=1):
        processed.append(doc.upper())
        # Emitted immediately during execution, NOT stored in graph state.
        writer({"type": "progress", "done": idx, "total": len(docs)})
    return {"processed": processed}

# Multiplex updates + custom events in one pass
for mode, chunk in graph.stream(
    {"docs": ["a", "b"], "processed": []},
    stream_mode=["updates", "custom"],
):
    if mode == "custom":
        print("UI event:", chunk)
    elif mode == "updates":
        print("State delta:", chunk)
```

Notice how `writer(...)` fires **inside** the loop before `process_documents` returns—perfect for streaming progress bars, intermediate citations, or SQL previews without bloating checkpoint storage.

## 9. Step-by-Step Implementation

1. Identify which events belong in **persisted state** (return dict) vs. **ephemeral UI telemetry** (`get_stream_writer()`).
2. Add `writer = get_stream_writer()` inside nodes (or helper functions/tools invoked by nodes).
3. Emit small, JSON-serializable dicts with an explicit discriminator field (e.g., `"event": "progress"`).
4. Consume `graph.stream(..., stream_mode=["updates", "custom"])` and dispatch by `mode`.
5. If delegating to nested subgraphs, enable `subgraphs=True` and handle `(namespace, mode, chunk)`.
6. In FastAPI/SSE backends, switch to `async for` with `graph.astream(...)` and serialize each event as `data: <json>\n\n`.

## 10. Practical Examples

See [`code/01_streaming.py`](./code/01_streaming.py) for a complete offline example covering:
- Comparing `stream_mode="values"` vs. `stream_mode="updates"`.
- Emitting real-time progress payloads via `get_stream_writer()`.
- Multiplexing `["updates", "custom"]` in one stream loop.
- Streaming a nested **subgraph** with `subgraphs=True` and asserting namespace tuples.

## 11. Expected Output

> **Note:** Output below is **illustrative** (`langgraph` is not preinstalled in this audit environment).

```text
=== 1. stream_mode='values' ===
  step 0: {'items': ['alpha', 'beta', 'gamma'], 'processed': [], 'summary': ''}
  step 1: {'items': ['alpha', 'beta', 'gamma'], 'processed': ['ALPHA', 'BETA', 'GAMMA'], 'summary': ''}
  step 2: {'items': ['alpha', 'beta', 'gamma'], 'processed': ['ALPHA', 'BETA', 'GAMMA'], 'summary': 'Processed 3 items'}

=== 2. stream_mode=['updates', 'custom'] ===
  [custom]  {'stage': 'transform', 'done': 1, 'total': 3}
  [custom]  {'stage': 'transform', 'done': 2, 'total': 3}
  [custom]  {'stage': 'transform', 'done': 3, 'total': 3}
  [updates] {'transform': {'processed': ['ALPHA', 'BETA', 'GAMMA']}}
  [updates] {'summarize': {'summary': 'Processed 3 items'}}

=== 3. Subgraph Streaming (subgraphs=True) ===
  Root updates: 2 | Subgraph custom events: 2
All streaming assertions passed.
```

## 12. Real-World Applications

- **Chat & Copilot UIs:** Stream tokens (`messages`) alongside retrieval citations and progress indicators (`custom`).
- **Long ETL / Research Pipelines:** Show per-document completion percentages and intermediate findings immediately.
- **Multi-Agent Dashboards:** Use `subgraphs=True` to render separate live activity cards for Researcher, Writer, and Reviewer subgraphs.
- **Backend Audit Logs:** Subscribe to `updates` to push structured transition metrics to OpenTelemetry/Datadog.

## 13. Advantages & Limitations

**Advantages**
- Zero extra infrastructure required for custom UI telemetry.
- Multiple modes can be consumed in a **single** graph execution.
- `get_stream_writer()` keeps ephemeral events out of checkpoints and state schemas.

**Limitations**
- `"custom"` events are **ephemeral**—they are not persisted in checkpoints, so reconnecting clients won't replay them automatically.
- `"values"` re-emits the entire state dict every superstep, which can become expensive for large states.
- Emitting thousands of tiny custom chunks per second can create backpressure on slow SSE clients.

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Calling `writer()` with non-serializable objects | Crashes SSE/JSON serialization downstream | Emit plain dicts/lists/primitives only. |
| Expecting custom events inside `stream_mode="updates"` | Custom payloads never appear | Explicitly include `"custom"` in `stream_mode`. |
| Unpacking 2-tuple when `subgraphs=True` | `ValueError: too many values to unpack` | Unpack `(namespace, mode, chunk)` for list mode + `subgraphs=True`. |
| Storing live progress percentages in `state` | Unnecessary checkpoint churn and larger DB rows | Use `get_stream_writer()` for ephemeral UI progress instead. |
| Blocking inside sync `stream()` in an async web server | Freezes the event loop | Use `await` / `async for` with `graph.astream()`. |

## 15. Best Practices

- **Prefer `"updates"` over `"values"`** in production to minimize payload bandwidth.
- **Use a consistent envelope** for custom payloads (e.g., `{"kind": "progress", "step": ..., "pct": ...}`).
- **Persist only meaningful domain outcomes** in state; stream transient UI chatter via `"custom"`.
- **Filter `"messages"` by `metadata["langgraph_node"]`** when only user-facing nodes (not internal graders/routers) should stream tokens to the user.

## 16. Comparison with Related Concepts

| Mode | Trigger Timing | Payload Shape | Persisted in Checkpointer? | Best For |
| :--- | :--- | :--- | :--- | :--- |
| `"values"` | End of each superstep | Full state snapshot | Yes (snapshot) | Debugging small state graphs |
| `"updates"` | As each node finishes | `{node_name: delta}` | Yes (writes) | Production state sync & logs |
| `"messages"` | Per LLM token | `(AIMessageChunk, metadata)` | Final message only | Token-by-token chat UIs |
| `"custom"` | Immediately on `writer(...)` | Any JSON-serializable object | **No (ephemeral)** | Progress bars, citations, status |
| `"debug"` | Internal task lifecycle | Detailed task/checkpoint dict | Metadata | Tracing & diagnostics |

## 17. Key Takeaways

1. LangGraph supports five stream modes: `values`, `updates`, `messages`, `custom`, and `debug`.
2. `get_stream_writer()` pushes real-time **ephemeral** events immediately from inside nodes or tools without polluting state.
3. Passing a list of modes yields `(mode, chunk)` tuples; enabling `subgraphs=True` prepends the `namespace` tuple.
4. Use `"updates"` + `"custom"` together as the default production pattern for rich, low-overhead UIs.
5. Prefer `astream()` in async web services to avoid blocking the event loop.

## 18. Interview Questions & Answers

1. **Q: Why should progress percentages be emitted via `get_stream_writer()` rather than stored in graph state?**
   **A:** Custom stream writes bypass the state barrier and checkpoint storage, so users see updates immediately without bloating checkpoint history or incurring unnecessary serialization I/O.

2. **Q: What happens if a node calls `get_stream_writer()` when the caller runs `graph.invoke()` instead of `graph.stream()`?**
   **A:** LangGraph returns a safe no-op writer so the same node code works cleanly in both streaming and non-streaming invocations (and unit tests).

3. **Q: How do you distinguish which node emitted a token in `stream_mode="messages"`?**
   **A:** Each yielded item is `(message_chunk, metadata)`. Inspect `metadata["langgraph_node"]` to suppress internal router/classifier tokens and display only final-answer tokens.

4. **Q: What tuple shape does `graph.stream(inp, stream_mode=["updates", "custom"], subgraphs=True)` yield?**
   **A:** It yields a 3-tuple: `(namespace, mode, chunk)`, where `namespace` is `()` for the root graph and a tuple of node/task identifiers for nested subgraphs.

5. **Q: What is the trade-off between `stream_mode="values"` and `stream_mode="updates"`?**
   **A:** `"values"` is self-contained (easy to replace client state wholesale) but sends redundant unchanged fields every superstep. `"updates"` sends only deltas (much smaller over the wire) but requires the consumer to track or merge updates by node.

## 19. Official Documentation & References

- [Streaming Guide](https://docs.langchain.com/oss/python/langgraph/streaming)
- [Use Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
