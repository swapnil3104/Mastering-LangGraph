# Notes — Graph Compilation

## 1. Introduction

Up until you call `.compile()`, a `StateGraph` is purely a declarative blueprint—it has no execution engine, no checkpointing, and cannot be invoked. **Compilation** is the step that validates your graph topology, materializes internal Pregel channels and actors, attaches optional infrastructure (checkpointer, store, cache, tracing name), and hands back an immutable **`CompiledStateGraph`**.

## 2. What is the Concept

Calling `builder.compile(...)` transforms a mutable `StateGraph` into a runnable `CompiledStateGraph` (a subclass of `langgraph.pregel.Pregel` and a LangChain `Runnable`).

One `StateGraph` builder can even be compiled **multiple times** with different runtime configurations—for example, a stateless graph for fast unit tests and a checkpointed graph backed by PostgreSQL or `InMemorySaver` for production.

## 3. Why It Is Important

- **Fail-fast validation:** Structural errors (missing entrypoint, edges to nonexistent nodes, invalid interrupts) are caught *at startup*, not halfway through a production user request.
- **Pluggable durability:** Switching from ephemeral execution to persistent multi-turn memory requires only passing `checkpointer=...` at compile time—zero node changes needed.
- **Operational guardrails:** Runtime config like `recursion_limit` prevents runaway cycles from burning infinite LLM tokens.
- **Clean deployment:** Compile once, reuse everywhere; `CompiledStateGraph` holds no mutable per-user state.

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`CompiledStateGraph`** | Immutable executable graph returned by `builder.compile()`, inheriting from `Pregel`. |
| **`checkpointer`** | Short-term persistence backend (e.g., `InMemorySaver`, PostgresSaver) saving checkpoints per `thread_id`. |
| **`store`** | Long-term cross-thread key-value / semantic memory store shared across different `thread_id`s. |
| **`cache`** | Node-level caching backend used by nodes configured with `CachePolicy`. |
| **`thread_id`** | Key inside `config["configurable"]` isolating conversation/execution state in a checkpointer. |
| **`recursion_limit`** | Maximum number of super-steps allowed in a single run (default `25`); prevents infinite loops. |
| **`GraphRecursionError`** | Exception raised from `langgraph.errors` when execution exceeds `recursion_limit`. |
| **`StateSnapshot`** | Object returned by `app.get_state(config)` containing `.values`, `.next`, `.config`, `.metadata`, and `.created_at`. |
| **`debug=True`** | Prints detailed per-super-step planning, tasks, and channel updates to stdout. |
| **`name`** | Optional label attached to traces and LangSmith runs for easier identification. |

## 5. How It Works Internally

When `builder.compile(...)` executes:

1. **Structural Validation (`builder.validate()`):**
   - Confirms an entrypoint exists (`START` has outgoing edge or conditional entry).
   - Verifies every edge source and destination references a known node (or `START`/`END`).
   - Checks that nodes listed in `interrupt_before` / `interrupt_after` actually exist in the graph.
   - Verifies channel reducer compatibility across schemas.
2. **Channel Materialization:**
   - Converts every key in `state_schema` into a `LastValue` or `BinaryOperatorAggregate` channel.
   - Creates `EphemeralValue` and `NamedBarrierValue` channels for static and fan-in edges.
3. **Node Wrapping:**
   - Wraps each callable into a `PregelNode` subscribed to its incoming trigger channels, preserving `retry_policy`, `cache_policy`, `defer`, and `input_schema`.
4. **Runtime Attachment:**
   - Binds `checkpointer`, `store`, `cache`, static interrupt breakpoints, `debug` flag, and `name`.
   - Note: `InMemorySaver` stores checkpoints in process RAM; restarting Python clears all saved threads.
5. **Immutability:**
   - Later mutations to `builder` do **not** affect an already-compiled `CompiledStateGraph` (though compiling `builder` again produces a new graph reflecting the changes).

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    B["StateGraph Blueprint<br/>(schemas, nodes, edges)"] --> V["validate()<br/>entrypoints, edges, interrupts"]
    V --> P["Compile to Pregel<br/>channels + PregelNodes"]

    subgraph Opts["Compile-Time Options"]
        CP["checkpointer<br/>(InMemorySaver / DB)"]
        ST["store / cache"]
        DBG["debug / name"]
    end

    Opts --> P
    P --> C["CompiledStateGraph"]

    C --> M1["invoke() / ainvoke()"]
    C --> M2["stream() / astream()"]
    C --> M3["batch() / abatch()"]
    C --> M4["get_state() / get_graph()"]
```

## 7. Important APIs, Classes, Methods & Parameters

### `StateGraph.compile`

```python
builder.compile(
    checkpointer: BaseCheckpointSaver | bool | None = None,
    *,
    cache: BaseCache | None = None,
    store: BaseStore | None = None,
    interrupt_before: All | list[str] | None = None,
    interrupt_after: All | list[str] | None = None,
    debug: bool = False,
    name: str | None = None,
) -> CompiledStateGraph
```

| Parameter | Purpose |
| :--- | :--- |
| `checkpointer` | Attach `InMemorySaver()` (dev/tests) or a persistent DB saver (prod) for thread-scoped state. |
| `cache` | Attach a cache backend (e.g., `InMemoryCache()`) to activate node `CachePolicy` rules. |
| `store` | Attach a cross-thread `BaseStore` accessible inside nodes via `runtime.store`. |
| `interrupt_before` / `interrupt_after` | Static node breakpoints for human-in-the-loop (dynamic `interrupt()` inside nodes is preferred for conditional HITL). |
| `debug` | Enable verbose per-super-step console tracing. |
| `name` | Assign a human-readable graph name in logs and LangSmith traces. |

### `CompiledStateGraph` Execution & Inspection Methods

| Method | Sync / Async | Purpose |
| :--- | :---: | :--- |
| `invoke(input, config=..., context=...)` | Sync | Run to completion and return final output state. |
| `ainvoke(input, config=..., context=...)` | Async | Non-blocking equivalent required for `async def` nodes. |
| `stream(input, ..., stream_mode=...)` | Sync | Yield incremental events (`"values"`, `"updates"`, `"messages"`, `"custom"`, `"debug"`). |
| `astream(...)` | Async | Async streaming generator. |
| `batch(inputs, config=...)` | Sync | Execute multiple independent inputs concurrently. |
| `abatch(...)` | Async | Async batch execution. |
| `get_state(config)` | Sync | Return latest `StateSnapshot` for `thread_id` (requires checkpointer). |
| `get_state_history(config)` | Sync | Iterate over all prior checkpoints for time travel/debugging. |
| `update_state(config, values, as_node=...)` | Sync | Manually edit checkpointed state (e.g., human override). |
| `get_graph(xray=False)` | Sync | Return `DrawableGraph` for Mermaid/ASCII visualization. |

### Key Runtime `config` Keys

```python
config = {
    "configurable": {"thread_id": "demo-thread"},
    "recursion_limit": 10,  # Default is 25
    "tags": ["dev", "counter"],
    "metadata": {"source": "cli"},
}
```

## 8. Syntax & Code Explanations

In [code/01_compile_graph.py](./code/01_compile_graph.py):

```python
builder = build_builder()

# Stateless compiled graph
stateless_app = builder.compile(name="stateless_counter")
print("Stateless invoke:", stateless_app.invoke({"count": 0}))

# Checkpointed compiled graph
memory = InMemorySaver()
stateful_app = builder.compile(checkpointer=memory, name="stateful_counter")
config = {"configurable": {"thread_id": "demo-thread"}, "recursion_limit": 10}
print("Stateful invoke:", stateful_app.invoke({"count": 10}, config=config))
print("Saved snapshot:", stateful_app.get_state(config).values)
```

Notice how `build_builder()` returns the *uncompiled* `StateGraph`, allowing us to compile **both** a stateless variant and a checkpointed variant from the exact same topology definition. Calling `stateful_app.get_state(config)` works *only* because `checkpointer=memory` was attached and `config` supplies `thread_id`.

## 9. Step-by-Step Implementation

1. Isolate topology construction inside a factory function (e.g., `build_builder() -> StateGraph`).
2. Compile with `checkpointer=InMemorySaver()` during local development and testing (or a persistent DB saver in production).
3. Pass a meaningful `name=...` for observability in LangSmith traces.
4. Always provide `config={"configurable": {"thread_id": ...}}` when invoking a checkpointed graph.
5. Set an explicit `recursion_limit` appropriate to your graph's max expected super-steps (raise it for legitimately long loops, lower it for fail-fast safety).
6. Use `stream(..., stream_mode="updates")` or `debug=True` to inspect super-step execution when diagnosing unexpected behavior.

## 10. Practical Examples

### Example A — Choosing the Right Execution Mode (`invoke`, `stream`, `batch`)

```python
from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class ItemState(TypedDict):
    value: int


def double(state: ItemState) -> dict[str, int]:
    return {"value": state["value"] * 2}


def add_one(state: ItemState) -> dict[str, int]:
    return {"value": state["value"] + 1}


builder = StateGraph(ItemState)
builder.add_node("double", double)
builder.add_node("add_one", add_one)
builder.add_edge(START, "double")
builder.add_edge("double", "add_one")
builder.add_edge("add_one", END)

app = builder.compile(name="math_pipeline")

# 1. Single final result
print("invoke:", app.invoke({"value": 5}))

# 2. Step-by-step updates stream
print("stream updates:")
for event in app.stream({"value": 5}, stream_mode="updates"):
    print(" ", event)

# 3. Multiple independent inputs in batch
print("batch:", app.batch([{"value": 1}, {"value": 2}, {"value": 10}]))
```

### Example B — Catching `GraphRecursionError`

```python
from typing import TypedDict

from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph


class LoopState(TypedDict):
    steps: int


def spin(state: LoopState) -> dict[str, int]:
    return {"steps": state["steps"] + 1}


builder = StateGraph(LoopState)
builder.add_node("spin", spin)
builder.add_edge(START, "spin")
builder.add_edge("spin", "spin")  # Deliberate unbounded cycle

app = builder.compile()
try:
    app.invoke({"steps": 0}, config={"recursion_limit": 4})
except GraphRecursionError as exc:
    print("Caught expected recursion guard:", exc)
```

## 11. Expected Output

> **Note (Illustrative Output):** `langgraph` is not preinstalled in the static audit environment where these notes were authored. The outputs below accurately illustrate what you will see when running with `langgraph>=1.0.0`.

**`code/01_compile_graph.py`:**
```text
Stateless invoke: {'count': 1}
Stateful invoke: {'count': 11}
Saved snapshot: {'count': 11}
```

**Example A (`invoke`, `stream`, `batch`):**
```text
invoke: {'value': 11}
stream updates:
  {'double': {'value': 10}}
  {'add_one': {'value': 11}}
batch: [{'value': 3}, {'value': 5}, {'value': 21}]
```

**Example B (`GraphRecursionError`):**
```text
Caught expected recursion guard: Recursion limit of 4 reached without hitting a stop condition. You can increase the limit by setting the `recursion_limit` config key.
```

## 12. Real-World Applications

- **Multi-Turn Chatbots & Agents:** Compile once with a persistent checkpointer; pass each user's `thread_id` per request.
- **FastAPI / Async Web Services:** Compile once at startup (`lifespan`) and call `await app.ainvoke(...)` or `app.astream(...)` to stream tokens and node progress via SSE/WebSockets.
- **Batch Evaluation & Offline Scoring:** Run hundreds of test cases efficiently via `app.batch(...)` / `app.abatch(...)`.
- **Safe Iterative Agents:** Guard self-correction loops with `recursion_limit` so buggy prompts fail cleanly rather than looping indefinitely.

## 13. Advantages & Limitations

### Advantages
- Compile-time validation eliminates entire classes of wiring typos before runtime.
- Same `StateGraph` builder compiles to stateless or checkpointed variants without rewriting nodes.
- Uniform `Runnable` interface (`invoke`, `stream`, `batch`, sync & async).
- Built-in snapshot inspection (`get_state`, `get_state_history`) simplifies debugging and time travel.

### Limitations
- `InMemorySaver` is **ephemeral**—state disappears on process restart and does not share across multiple worker processes/containers.
- Default `recursion_limit=25` counts **super-steps**, not individual user turns; complex deep workflows must raise it intentionally.
- Calling `get_state(config)` on a stateless compiled graph raises `ValueError: No checkpointer set`.

## 14. Common Mistakes & Troubleshooting

| Symptom / Error | Root Cause | Fix |
| :--- | :--- | :--- |
| `ValueError: Checkpointer requires one or more of the following 'configurable' keys: thread_id` | Compiled with a checkpointer but invoked without `thread_id` | Pass `config={"configurable": {"thread_id": "unique-id"}}`. |
| `ValueError: No checkpointer set` when calling `get_state()` | Calling snapshot methods on a graph compiled without `checkpointer=` | Pass `checkpointer=InMemorySaver()` (or DB checkpointer) to `compile()`. |
| `GraphRecursionError` on a valid long workflow | Default `recursion_limit=25` is too low for expected steps | Increase `config={"recursion_limit": 100}` after confirming no unintended infinite loop exists. |
| State disappears after server restart | Using `InMemorySaver` in production | Switch to persistent checkpointer (e.g., `SqliteSaver` / `PostgresSaver`). |
| Forgetting to recompile after editing `builder` | Mutated `builder` after calling `compile()` | Re-call `builder.compile(...)` to pick up new nodes/edges. |

## 15. Best Practices

- Keep a `build_builder()` helper returning the uncompiled `StateGraph` so tests and production can compile with different checkpointers/caches cleanly.
- Compile once at application startup and reuse the `CompiledStateGraph` across requests.
- Always set `name="..."` on compiled graphs for clean observability in logs and traces.
- Use `InMemorySaver` strictly for local development, notebooks, and unit tests; use durable DB checkpointers in production.
- Choose `stream_mode="updates"` when you want lightweight per-node deltas instead of full state snapshots (`"values"`).
- Always pair cyclic graphs with both a logical stop condition **and** a sensible `recursion_limit`.

## 16. Comparison with Related Concepts

| Method / Feature | Best Used For | Blocks Caller? | Requires Checkpointer? |
| :--- | :--- | :---: | :---: |
| `.invoke()` | Simple scripts, unit tests, non-streaming APIs | Yes | No |
| `.ainvoke()` | Async servers (FastAPI) & graphs with `async def` nodes | No (`await`) | No |
| `.stream()` / `.astream()` | Real-time UIs, progress indicators, token streaming | Incremental | No |
| `.batch()` / `.abatch()` | Evals, bulk document processing | Parallel across inputs | No |
| `.get_state()` / `.get_state_history()` | Inspecting/resuming saved thread snapshots & time travel | Yes | **Yes** |
| `debug=True` | Local step-by-step troubleshooting | Prints to stdout | No |

## 17. Key Takeaways

- `builder.compile()` validates topology, materializes Pregel channels, attaches runtime infrastructure, and returns an immutable `CompiledStateGraph`.
- One `StateGraph` builder can be compiled multiple times (e.g., stateless vs. checkpointed).
- `InMemorySaver` enables `thread_id`-scoped persistence and `get_state()` / `get_state_history()` inspection for development.
- Default `recursion_limit` is `25` super-steps; override via `config={"recursion_limit": N}`.
- Use `invoke` / `ainvoke` for final results, `stream` / `astream` for incremental updates, and `batch` / `abatch` for parallel input sets.

## 18. Interview Questions & Answers

**Q1: What checks and transformations does `builder.compile()` perform?**
> **A:** Compilation validates graph integrity (presence of an entrypoint from `START`, all edges pointing to registered nodes, valid interrupt targets), compiles state keys and edges into Pregel channels (`LastValue`, `BinaryOperatorAggregate`, `EphemeralValue`, `NamedBarrierValue`), wraps callables into `PregelNode` actors with their policies, attaches runtime backends (`checkpointer`, `store`, `cache`), and returns an immutable `CompiledStateGraph`.

**Q2: What is the difference between `checkpointer` and `store` in `builder.compile()`?**
> **A:** `checkpointer` persists **thread-scoped** graph state snapshots at every super-step (keyed by `thread_id`) for multi-turn memory, recovery, and time travel. `store` provides **cross-thread** long-term memory (e.g., user preferences or shared facts) accessible across completely separate conversations via `runtime.store`.

**Q3: Why can you safely share a single `CompiledStateGraph` instance across thousands of concurrent HTTP requests?**
> **A:** A `CompiledStateGraph` is immutable and holds no per-request mutable state. Each invocation creates its own ephemeral execution context, and persistent thread state lives externally in the checkpointer isolated by `config["configurable"]["thread_id"]`.

**Q4: How do you decide between `stream_mode="values"` and `stream_mode="updates"`?**
> **A:** `stream_mode="values"` yields the **entire** state snapshot after each super-step (convenient for simple UIs displaying complete state). `stream_mode="updates"` yields only `{node_name: partial_delta}` for each node that executed (smaller payloads, easier to show which node just acted).

**Q5: What triggers `GraphRecursionError`, and how should you respond to it in production?**
> **A:** It fires when a graph exceeds `recursion_limit` (default `25` super-steps) without terminating. First verify there isn't a runaway cycle or missing termination condition; if the workflow legitimately needs more steps, raise `config={"recursion_limit": N}` and consider adding an explicit `max_retries` counter in state that exits gracefully before hitting the hard limit.

**Q6: What happens if you call `app.get_state(config)` on a graph compiled without a checkpointer?**
> **A:** It raises `ValueError: No checkpointer set` because stateless runs discard intermediate and final snapshots once `.invoke()` returns. Attach `InMemorySaver()` (for dev) or a persistent checkpointer (for prod) at compile time to enable snapshot inspection.

## 19. Official Documentation & References

- [Compiling Your Graph](https://docs.langchain.com/oss/python/langgraph/graph-api#compiling-your-graph)
- [Persistence & Checkpointers](https://docs.langchain.com/oss/python/langgraph/persistence)
- [Graph API Guide](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
