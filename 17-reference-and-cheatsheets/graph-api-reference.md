# Graph API Reference (`langgraph >= 1.0.0`)

Concise technical reference for LangGraph's Graph API builder, primitives, runtime objects, and compiled graph interface.

---

## 1. Core Imports

```python
from langgraph.graph import START, END, StateGraph, MessagesState
from langgraph.graph.message import add_messages, RemoveMessage
from langgraph.types import Command, Send, interrupt, RetryPolicy, CachePolicy, Overwrite
from langgraph.runtime import Runtime
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.errors import GraphRecursionError, InvalidUpdateError
```

---

## 2. `StateGraph` Constructor

```python
StateGraph(
    state_schema: type[Any],
    *,
    context_schema: type[Any] | None = None,
    input_schema: type[Any] | None = None,
    output_schema: type[Any] | None = None,
)
```

| Parameter | Current Status | Purpose |
| :--- | :---: | :--- |
| `state_schema` | Current | Full internal state schema shared by nodes and channels |
| `context_schema` | Current (`>=1.0`) | Typed schema for immutable run-scoped dependencies injected via `Runtime[T]` |
| `input_schema` | Current (`>=1.0`) | Public input contract filtering/validating caller inputs |
| `output_schema` | Current (`>=1.0`) | Public output contract stripping internal scratchpad fields |
| `config_schema` | Deprecated | Replaced by `context_schema` |
| `input` / `output` | Deprecated | Replaced by `input_schema` / `output_schema` |

---

## 3. Graph Builder Methods (`StateGraph`)

| Method | Signature Summary | Purpose & Notes |
| :--- | :--- | :--- |
| `.add_node(node, action=None, ...)` | `metadata`, `input_schema`, `retry_policy`, `cache_policy`, `destinations`, `defer` | Register a sync/async function or compiled subgraph. Pass `destinations` when a node returns `Command(goto=...)` so visualizations know all edges. |
| `.add_edge(start_key, end_key)` | `start_key: str \| list[str]`, `end_key: str` | Add static edge. Pass a list of source nodes (`["a", "b"]`) for a fan-in join edge waiting on all branches. |
| `.add_sequence(nodes)` | `nodes: Sequence[Node]` | Convenience method wiring a linear chain of nodes with static edges. |
| `.add_conditional_edges(source, path, path_map=None)` | `path: Callable[[State], str \| list[str]]` | Dynamic routing after `source` completes. Return `Send` objects for map-reduce fan-out. Always provide `path_map` (or `Literal[...]` return annotation) for clarity and accurate Mermaid export. |
| `.set_entry_point(key)` | Legacy shorthand | Equivalent to `.add_edge(START, key)`. Prefer explicit `START` edge in new code. |
| `.set_finish_point(key)` | Legacy shorthand | Equivalent to `.add_edge(key, END)`. Prefer explicit `END` edge in new code. |
| `.compile(...)` | `checkpointer`, `store`, `cache`, `interrupt_before`, `interrupt_after`, `debug`, `name` | Validates topology, unreachable nodes, and channel reducers; returns `CompiledStateGraph`. |

---

## 4. `CompiledStateGraph` Execution & Inspection Methods

| Method | Sync / Async | Key Parameters | Return / Behavior |
| :--- | :---: | :--- | :--- |
| `.invoke()` | Sync | `input`, `config`, `context`, `stream_mode`, `output_keys`, `interrupt_before`, `interrupt_after`, `version` | Runs graph to completion (or interrupt) and returns final state dict (or v2 envelope with `interrupts`). |
| `.ainvoke()` | Async | Same as `.invoke()` | Async variant for FastAPI / asyncio services. |
| `.batch()` / `.abatch()` | Sync / Async | `inputs`, `config`, `return_exceptions` | Executes multiple independent inputs concurrently up to `max_concurrency`. |
| `.stream()` / `.astream()` | Sync / Async | `input`, `config`, `context`, `stream_mode`, `subgraphs=False` | Yields incremental events per super-step, node update, token, or custom payload. |
| `.get_state(config)` | Sync (`aget_state`) | `config` with `thread_id` (and optional `checkpoint_id`), `subgraphs=False` | Returns `StateSnapshot` (`values`, `next`, `config`, `metadata`, `tasks`, `interrupts`). |
| `.get_state_history(config)` | Sync (`aget_state_history`) | `config`, `filter`, `before`, `limit` | Yields historical `StateSnapshot` records newest-first for auditing and time travel. |
| `.update_state(config, values, as_node=None)` | Sync (`aupdate_state`) | `values` dict, optional `as_node` | Patches checkpointed state (applying reducers) and creates a new checkpoint branch. |
| `.get_graph(xray=False)` | Sync (`aget_graph`) | `xray: bool \| int` | Returns drawable graph topology; set `xray=True` to expand embedded subgraphs. |

---

## 5. Control-Flow Primitives (`langgraph.types`)

| Primitive | Key Fields | Purpose |
| :--- | :--- | :--- |
| `Command` | `graph`, `update`, `resume`, `goto` | Combine state update + dynamic routing from inside a node, or resume an interrupt. Use `graph=Command.PARENT` inside a subgraph to target parent nodes. |
| `Send` | `(node: str, arg: Any)` | Dynamically spawn one or more parallel node executions with custom per-worker input payloads (map-reduce). |
| `interrupt(value)` | JSON-serializable `value` | Pause node execution, persist checkpoint, and surface `value` to caller; returns the object passed to `Command(resume=...)`. |
| `RetryPolicy` | `initial_interval`, `backoff_factor`, `max_interval`, `max_attempts`, `jitter`, `retry_on` | Automatic per-node exponential backoff retry for transient errors. |
| `CachePolicy` | `key_func`, `ttl` | Node-level result caching (requires compiling with a `cache` backend). |
| `Overwrite` | `Overwrite(value)` | Bypass a channel's reducer for a single update and replace the value directly. |

---

## 6. Deprecated vs Current Mapping

| Deprecated (Avoid) | Current (`>= 1.0.0`) |
| :--- | :--- |
| `langgraph.prebuilt.create_react_agent` | `langchain.agents.create_agent` |
| `langgraph.graph.MessageGraph` | `StateGraph(MessagesState)` |
| `StateGraph(..., config_schema=...)` | `StateGraph(..., context_schema=...)` |
| `StateGraph(..., input=..., output=...)` | `StateGraph(..., input_schema=..., output_schema=...)` |
| `builder.set_entry_point("a")` | `builder.add_edge(START, "a")` |
| `builder.set_finish_point("z")` | `builder.add_edge("z", END)` |

---

## 7. Official References

- [Graph API Overview](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
