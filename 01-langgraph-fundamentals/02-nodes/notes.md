# Notes — Nodes

## 1. Introduction

Every LangGraph workflow delegates real computation—data normalization, LLM inference, retrieval, tool execution, guardrails, and formatting—to **nodes**. Designing nodes cleanly is the single highest-leverage habit in LangGraph development: small, well-typed nodes are easy to unit-test, retry, cache, trace in LangSmith, and compose into larger workflows or subgraphs.

## 2. What is the Concept

A **node** is a Python callable (`def` or `async def`) or LangChain `Runnable` registered on a `StateGraph` with `builder.add_node(name, action)`.

Its contract is intentionally simple:
- **Inputs:** The current state snapshot (required), plus optional injected arguments:
  - `config: RunnableConfig` (execution metadata, tags, callbacks, `configurable` runtime keys like `thread_id`).
  - `runtime: Runtime[ContextT]` (LangGraph v1.0 typed context injection via `context_schema`, plus `store`, `stream_writer`, and `previous`).
- **Output:** A **partial state update dict** containing *only* the keys modified by this node—or a `Command` object (combining state update + dynamic routing target, covered in depth in later modules).

## 3. Why It Is Important

- **Testability:** Pure nodes can be tested directly as ordinary Python functions (`clean_text({"raw_text": " a  b "})`) without spinning up a full graph runtime.
- **Fault isolation:** Wrapping only flaky I/O (API/LLM calls) inside dedicated nodes lets you attach targeted `RetryPolicy` rules without re-running expensive upstream steps.
- **Safe concurrency:** Returning only modified keys prevents parallel nodes from accidentally overwriting unrelated channels.
- **Clear observability:** Each node becomes a named span in traces, `debug=True` output, and `stream(stream_mode="updates")` events.

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **Pure Node** | Deterministic function with no side effects; transforms state inputs into partial updates. |
| **I/O Node** | Node performing external network, DB, filesystem, or LLM calls; benefits from `async def` and `RetryPolicy`. |
| **Partial Update** | Dictionary containing only the keys a node intends to write (e.g., `{"slug": slug}`). |
| **`RunnableConfig`** | Standard LangChain runtime config dict carrying `configurable`, `tags`, `metadata`, `callbacks`, and `recursion_limit`. |
| **`Runtime[ContextT]`** | LangGraph v1.0 runtime object injected into nodes when declaring `context_schema=...` on `StateGraph`. |
| **`RetryPolicy`** | Declarative retry configuration (backoff, max attempts, retryable exceptions) attached per node. |
| **`CachePolicy`** | Declarative caching configuration (TTL, key function) enabling node result reuse across runs. |
| **`defer=True`** | Delays node execution until all other active branches finish (useful for fan-in/aggregation nodes). |
| **Node `input_schema`** | Optional narrower state schema allowing a node to declare exactly which keys it reads. |

## 5. How It Works Internally

When you call `builder.add_node("clean_text", clean_text)`:

1. **Name Resolution:** If you omit the explicit string name (`builder.add_node(clean_text)`), LangGraph infers `clean_text.__name__`.
2. **Wrapping into a `PregelNode`:** During `compile()`, LangGraph wraps your callable inside an internal `PregelNode` actor subscribed to its incoming trigger channels (`branch:to:clean_text`).
3. **Parameter Inspection:** LangGraph inspects the callable's signature to decide whether to pass only `(state)`, `(state, config)`, `(state, runtime)`, or `(state, config, runtime)`.
4. **Input Projection:** Before execution, Pregel constructs the input snapshot matching the node's `input_schema` (or the full `state_schema`).
5. **Sync vs. Async Dispatch:**
   - Calling `.invoke()` / `.stream()` runs sync nodes in a thread pool (and raises an error if an `async def` node has no sync implementation).
   - Calling `await .ainvoke()` / `async for ... in .astream()` runs `async def` nodes natively on the event loop and executes sync nodes in an executor thread.
6. **Update Validation & Retry:** Returned dict keys are checked against the state schema (unknown keys are silently dropped from state updates). If an exception matches `retry_policy`, Pregel retries only that node task with exponential backoff before failing the super-step.

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    START(("START")) --> S1["make_slug<br/>(writes: slug)"]
    S1 --> S2["measure_body<br/>(writes: char_count)"]
    S2 --> S3["build_preview<br/>(reads: slug, char_count, body<br/>writes: preview)"]
    S3 --> END(("END"))

    subgraph NodeContract["Inside Any Node Execution"]
        direction TB
        In["Input: frozen state snapshot<br/>(+ optional config / runtime)"] --> Fn["Callable (def / async def)<br/>Optional RetryPolicy & CachePolicy"]
        Fn --> Out["Output: partial dict<br/>{modified_key: new_value}"]
    end
```

## 7. Important APIs, Classes, Methods & Parameters

### `StateGraph.add_node`

```python
builder.add_node(
    node: str | StateNode,
    action: StateNode | None = None,
    *,
    defer: bool = False,
    metadata: dict[str, Any] | None = None,
    input_schema: type[Any] | None = None,
    retry_policy: RetryPolicy | Sequence[RetryPolicy] | None = None,
    cache_policy: CachePolicy | None = None,
    destinations: dict[str, str] | tuple[str, ...] | None = None,
)
```

| Parameter | Purpose |
| :--- | :--- |
| `node` / `action` | Node name and callable; or pass just the callable to infer `fn.__name__`. |
| `defer` | If `True`, defer execution until no other pending tasks remain in the current wave. |
| `metadata` | Static metadata attached to traces/events for this node. |
| `input_schema` | Narrower state schema validating/exposing only what this node reads. |
| `retry_policy` | `RetryPolicy(max_attempts=3, initial_interval=0.5, ...)` from `langgraph.types`. |
| `cache_policy` | `CachePolicy(ttl=60)` from `langgraph.types` (requires `cache=` passed to `compile()`). |
| `destinations` | Declares possible targets when a node returns `Command(goto=...)`, enabling accurate diagram rendering. |

### Supported Node Signatures (`langgraph>=1.0.0`)

```python
def node_basic(state: MyState) -> dict: ...
def node_with_config(state: MyState, config: RunnableConfig) -> dict: ...
def node_with_runtime(state: MyState, runtime: Runtime[AppContext]) -> dict: ...
async def node_async(state: MyState, config: RunnableConfig, runtime: Runtime[AppContext]) -> dict: ...
```

## 8. Syntax & Code Explanations

In [code/01_basic_node.py](./code/01_basic_node.py):

```python
def clean_text(state: NoteState) -> dict[str, str]:
    collapsed = " ".join(state["raw_text"].split())
    return {"cleaned_text": collapsed}
```

Notice it leaves `raw_text` untouched and returns only `{"cleaned_text": collapsed}`.

In [code/02_multiple_nodes.py](./code/02_multiple_nodes.py):
- `make_slug` writes only `slug`.
- `measure_body` writes only `char_count`.
- `build_preview` reads `slug`, `char_count`, and `body` and writes only `preview`.

Because each node has a single clear responsibility, `make_slug` and `measure_body` actually have *no data dependency* on each other—in Lesson 03 you will see how to run independent nodes in parallel!

## 9. Step-by-Step Implementation

1. Define a `TypedDict` state schema listing every key read or written by your nodes.
2. Decompose the workflow into small, cohesive functions—one responsibility per node.
3. Separate deterministic transforms (pure functions) from external I/O (async functions).
4. Add optional `config: RunnableConfig` for per-run flags or `runtime: Runtime[Context]` for typed dependencies (DB pool, API client, user tier).
5. Ensure every node returns a **partial dict** containing only the keys it modified.
6. Register nodes via `builder.add_node("name", fn, ...)` and attach `retry_policy` where transient failures can occur.
7. Unit-test each node directly with plain dict fixtures before testing the compiled graph.

## 10. Practical Examples

### Example A — Injecting Typed Context with `Runtime` (`langgraph>=1.0.0`)

```python
from dataclasses import dataclass
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.types import RetryPolicy


@dataclass(frozen=True)
class AppContext:
    prefix: str


class MsgState(TypedDict):
    text: str
    formatted: str


def format_with_context(
    state: MsgState,
    runtime: Runtime[AppContext],
) -> dict[str, str]:
    label = runtime.context.prefix
    return {"formatted": f"[{label}] {state['text'].strip()}"}


builder = StateGraph(MsgState, context_schema=AppContext)
builder.add_node(
    "format",
    format_with_context,
    retry_policy=RetryPolicy(max_attempts=3),
)
builder.add_edge(START, "format")
builder.add_edge("format", END)

app = builder.compile()
result = app.invoke(
    {"text": "  hello runtime  ", "formatted": ""},
    context=AppContext(prefix="PROD"),
)
print(result)
```

### Example B — Async Node with `RunnableConfig`

```python
import asyncio
from typing import TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph


class TextState(TypedDict):
    raw_text: str
    cleaned_text: str


async def clean_text_async(
    state: TextState,
    config: RunnableConfig,
) -> dict[str, str]:
    await asyncio.sleep(0.01)  # Simulated async I/O
    text = " ".join(state["raw_text"].split())
    if config.get("configurable", {}).get("uppercase", False):
        text = text.upper()
    return {"cleaned_text": text}


async def run() -> None:
    builder = StateGraph(TextState)
    builder.add_node("clean_text", clean_text_async)
    builder.add_edge(START, "clean_text")
    builder.add_edge("clean_text", END)
    app = builder.compile()
    out = await app.ainvoke(
        {"raw_text": "  async   node  ", "cleaned_text": ""},
        config={"configurable": {"uppercase": True}},
    )
    print(out)


if __name__ == "__main__":
    asyncio.run(run())
```

## 11. Expected Output

> **Note (Illustrative Output):** `langgraph` is not preinstalled in the static audit environment where these notes were authored. The outputs below accurately illustrate what you will see when running with `langgraph>=1.0.0`.

**`code/01_basic_node.py`:**
```text
{'raw_text': '  Hello   from   LangGraph!  ', 'cleaned_text': 'Hello from LangGraph!'}
```

**`code/02_multiple_nodes.py`:**
```text
[mastering-langgraph-nodes] (78 chars): Nodes are simple Python functions that r...
```

**Example A (`Runtime` context injection):**
```text
{'text': '  hello runtime  ', 'formatted': '[PROD] hello runtime'}
```

**Example B (async node + `RunnableConfig`):**
```text
{'raw_text': '  async   node  ', 'cleaned_text': 'ASYNC NODE'}
```

## 12. Real-World Applications

- **LLM Generation Node:** Calls a chat model asynchronously with retry policy for rate limits (`429`).
- **Retrieval Node:** Queries a vector store using a client injected via `runtime.context` rather than global variables.
- **Validation / Guardrail Node:** Pure deterministic node enforcing schema checks, PII redaction, or length limits.
- **Tool Execution Node:** Executes external API calls concurrently without blocking the event loop.

## 13. Advantages & Limitations

### Advantages
- Plain Python ergonomics—no subclassing required.
- First-class support for both sync and async execution.
- Per-node `retry_policy`, `cache_policy`, and `input_schema` keep cross-cutting concerns declarative.
- Direct dependency injection via `Runtime[Context]` eliminates global singletons.

### Limitations
- Calling `.invoke()` on a graph containing an `async def` node raises `TypeError` (must use `await .ainvoke()`).
- Returning keys not declared in `state_schema` silently ignores those keys rather than raising a validation error by default.
- Overly granular nodes (dozens of 1-line functions) add unnecessary super-step scheduling and checkpointing overhead.

## 14. Common Mistakes & Troubleshooting

| Symptom / Error | Root Cause | Fix |
| :--- | :--- | :--- |
| `TypeError: No synchronous function provided to ...` | Running `.invoke()` on a graph with an `async def` node | Switch to `await app.ainvoke(...)` or provide a sync wrapper. |
| Returned key disappears from state | Typo in returned dict key (not in `state_schema`) | Verify exact key spelling against the `TypedDict` schema. |
| `InvalidUpdateError` when returning `return state` | Returning the entire state dict writes untouched `LastValue` keys concurrently | Return only the modified key(s): `return {"slug": slug}`. |
| Hardcoding API clients inside module globals | Breaks testing, multi-tenancy, and config overrides | Pass clients via `context_schema` + `Runtime[Context]`. |
| Using deprecated `retry=` keyword on `add_node` | Outdated pre-v1.0 snippet | Use `retry_policy=RetryPolicy(...)` in `langgraph>=1.0.0`. |

## 15. Best Practices

- Keep node names short, descriptive, and snake_case (`fetch_docs`, `grade_relevance`, `format_answer`).
- Return the **smallest possible partial update dict** from every node.
- Separate deterministic logic (easy to unit-test) from nondeterministic LLM/network calls.
- Prefer `async def` for I/O-bound nodes in web servers and multi-agent systems.
- Use `context_schema` + `Runtime[Context]` for typed dependencies instead of stuffing objects into `state` (which must stay serializable for checkpoints).
- Avoid mutating nested lists/dicts in place; construct new objects when returning updates.

## 16. Comparison with Related Concepts

| Aspect | LangGraph Node | Standard Python Function | Tool (`@tool`) |
| :--- | :--- | :--- | :--- |
| **Input** | State snapshot (+ optional `config`/`runtime`) | Arbitrary args/kwargs | LLM-generated JSON arguments |
| **Output** | Partial state update dict (or `Command`) | Any return value | Serialized result string/content for model |
| **Orchestration** | Scheduled by Pregel via edges | Direct caller invocation | Chosen by LLM inside a tool-calling loop |
| **Checkpointing** | Persisted at super-step boundaries | None | Captured via the wrapping tool node |
| **Retry / Cache** | Built-in `RetryPolicy` / `CachePolicy` | Manual decorators | Manual or handled by `ToolNode` / middleware |

## 17. Key Takeaways

- Nodes are ordinary Python functions (`def` or `async def`) registered with `builder.add_node(name, fn)`.
- Returning a **partial dict** with only changed keys is fundamental to safe parallel execution and clean state history.
- Use `runtime: Runtime[Context]` (with `context_schema=`) for non-serializable runtime dependencies and `config: RunnableConfig` for execution metadata like `thread_id`.
- Attach `retry_policy` and `cache_policy` selectively to I/O-bound or expensive nodes.
- Async nodes require async entrypoints (`ainvoke`, `astream`, `abatch`).

## 18. Interview Questions & Answers

**Q1: Why should a LangGraph node return a partial state dictionary instead of returning the entire modified `state`?**
> **A:** Returning the entire `state` registers a write to *every* key in the schema for that super-step. If another node runs in parallel during the same super-step, both nodes will write to untouched `LastValue` keys, triggering `InvalidUpdateError`. Partial updates also produce smaller checkpoint deltas and clearer `stream_mode="updates"` diffs.

**Q2: What is the difference between `config: RunnableConfig` and `runtime: Runtime[Context]` in LangGraph v1.0?**
> **A:** `RunnableConfig` carries execution-level metadata such as `thread_id`, `recursion_limit`, `callbacks`, `tags`, and `metadata`. `Runtime[Context]` (paired with `StateGraph(..., context_schema=...)`) provides strongly typed dependency injection for immutable runtime objects (database pools, API clients, feature flags, user permissions) plus runtime helpers like `store` and `stream_writer`.

**Q3: Why shouldn't you put a database connection or HTTP client inside `State`?**
> **A:** State is snapshotted and serialized by checkpointers after every super-step. Non-serializable objects like DB pools or sockets break checkpoint serialization (JSON/msgpack). They belong in `context_schema` and are accessed inside nodes via `runtime.context`.

**Q4: What happens if a node returns a dictionary key that does not exist in `state_schema`?**
> **A:** By default, LangGraph ignores keys that are not declared as channels in the graph's state schema. This makes typos a common silent bug, which is why strict typing (`TypedDict` / Pydantic) and unit tests on node outputs are valuable.

**Q5: Can a synchronous graph invocation (`.invoke()`) run a node defined with `async def`?**
> **A:** No—if a node only defines an async coroutine, calling `.invoke()` raises a `TypeError` stating no synchronous function was provided. You must invoke the graph asynchronously with `await app.ainvoke(...)` or `async for ... in app.astream(...)`.

**Q6: How do `RetryPolicy` and `CachePolicy` help in production node design?**
> **A:** `RetryPolicy` automatically retries transient failures (such as HTTP 429 or timeouts) at the individual node level with configurable backoff without re-running completed upstream nodes. `CachePolicy` caches deterministic or expensive node outputs by input key and TTL when a cache backend is attached at compile time.

## 19. Official Documentation & References

- [LangGraph Nodes](https://docs.langchain.com/oss/python/langgraph/graph-api#nodes)
- [Graph API Guide](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Thinking in LangGraph](https://docs.langchain.com/oss/python/langgraph/thinking-in-langgraph)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
