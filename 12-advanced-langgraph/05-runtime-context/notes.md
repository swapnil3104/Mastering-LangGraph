# Notes — Runtime Context

> Module: **12 — Advanced LangGraph** | Subtopic: **05 — Runtime Context**

---

## 1. Introduction

Production agents rarely run in a vacuum. A single compiled graph serves thousands of tenants with different API clients, user IDs, locales, feature flags, safety tiers, and long-term memory stores. Putting those values inside `StateGraph` state pollutes every checkpoint, risks leaking secrets to storage, and breaks serialization when objects like HTTP clients or DB pools cannot be msgpack-encoded. LangGraph `>=1.0.0` solves this cleanly with **`context_schema`** and **`Runtime[Context]`**.

## 2. What Is the Concept

**Runtime context** is a typed, read-only, **per-invocation dependency bag** passed alongside graph input via `graph.invoke(input, context=ctx)`. Inside any node that declares `runtime: Runtime[MyContext]` as its second parameter, LangGraph automatically injects the `Runtime` object carrying:

- **`runtime.context`**: Your typed context instance (e.g., `TenantContext(user_id="u1", tier="pro")`).
- **`runtime.store`**: The `BaseStore` instance attached at `compile(store=...)` for cross-thread long-term memory.
- **`runtime.stream_writer`**: Callable to emit custom stream events (`stream_mode="custom"`).
- **`runtime.previous`**: Prior checkpoint value when applicable (in Functional API workflows).

## 3. Why It Is Important

- **Clean Separation of Concerns:** Mutable workflow data stays in `state`; immutable environment/user dependencies stay in `context`.
- **Zero Checkpoint Bloat or Secret Leakage:** Database connections, bearer tokens, and SDK clients stay in memory for the run instead of being serialized into Postgres/Redis checkpoints.
- **Strong Typing & Testability:** Unit tests simply pass a fake context (e.g., mock pricing service or `strict_mode=True`) without monkey-patching globals.
- **Safe Multi-Tenancy:** One compiled singleton graph serves all users while enforcing tenant isolation through `runtime.context.tenant_id`.

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`context_schema`** | Schema passed to `StateGraph(State, context_schema=Ctx)` declaring the expected type of `context`. |
| **`Runtime[Ctx]`** | Generic object from `langgraph.runtime` injected into nodes declaring `runtime: Runtime[Ctx]`. |
| **`context=` kwarg** | Argument to `invoke()`, `ainvoke()`, `stream()`, `astream()` supplying the runtime context instance. |
| **`BaseStore` / `InMemoryStore`** | Cross-thread key-value/semantic store exposed at `runtime.store`. |
| **`config["configurable"]`** | Low-level dict holding runtime control keys like `thread_id` and `checkpoint_id`. |
| **Static vs. Dynamic Config** | `context` is typed dependency injection (`>=1.0.0`); `config_schema` is the deprecated predecessor. |

## 5. How It Works Internally

1. **Registration:** When you construct `StateGraph(State, context_schema=TenantContext)`, LangGraph records `context_schema` on the builder and compiled graph.
2. **Invocation Binding:** On `graph.invoke(payload, config=..., context=TenantContext(...))`, the Pregel runner attaches your `context` object—together with the compiled `store` and active `stream_writer`—into a `Runtime` instance scoped strictly to that invocation (propagating into subgraphs automatically).
3. **Signature Inspection:** At node compilation/wrapping time, LangGraph inspects whether the node function accepts a `runtime` parameter. If present, it injects the live `Runtime[Context]` automatically; nodes that only declare `(state)` continue working with zero overhead.
4. **Exclusion from Checkpoints:** Unlike `state` channels, `runtime.context` is **never** passed to the checkpointer serializer, so non-serializable objects (clients, locks, callables) work safely.

## 6. Architecture & Execution Flow

```mermaid
flowchart TB
    CALL(["graph.invoke(input, config={'configurable': {'thread_id': 't1'}}, context=TenantCtx)"])
    CALL --> RT["Build Invocation Runtime\ncontext = TenantCtx\nstore = InMemoryStore\nstream_writer = writer_fn"]
    RT --> CP[("Checkpointer\nStores STATE ONLY\n(no secrets/clients)")]
    RT --> N1["node_a(state, runtime: Runtime[TenantCtx])"]
    N1 --> ST[("BaseStore\nruntime.store.get/put")]
    N1 --> SW["Custom Stream Event\nruntime.stream_writer(...)"]
    N1 --> N2["node_b(state, runtime: Runtime[TenantCtx])"]
    N2 --> OUT(["Final Output State"])
```

## 7. Important APIs, Classes, Methods & Parameters

- **`from langgraph.runtime import Runtime`**:
  - `runtime.context: ContextT` — typed context instance supplied via `context=...`.
  - `runtime.store: BaseStore | None` — long-term cross-thread memory store compiled with the graph.
  - `runtime.stream_writer: StreamWriter` — callable emitting payloads to `stream_mode="custom"`.
- **`StateGraph(state_schema, context_schema=MyContext)`**: Replaces deprecated `config_schema`.
- **`builder.compile(checkpointer=..., store=InMemoryStore())`**: Attaches the `store` exposed on `runtime.store`.
- **`graph.invoke(input, config=..., context=MyContext(...))`**: Supplies runtime dependencies per call.
- **`from langgraph.config import get_config, get_store, get_stream_writer`**: Alternative helper accessors inside deeply nested utility functions where threading `runtime` isn't ergonomic.

## 8. Syntax & Code Explanations

```python
from dataclasses import dataclass
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore

@dataclass(frozen=True)
class AppContext:
    tenant_id: str
    tier: str
    max_items: int = 3

class WorkflowState(TypedDict):
    query: str
    preferences: dict[str, object]
    response: str

def load_prefs(state: WorkflowState, runtime: Runtime[AppContext]) -> dict[str, object]:
    ctx = runtime.context
    assert runtime.store is not None
    # Namespace strictly by tenant_id from immutable runtime context
    item = runtime.store.get(("prefs", ctx.tenant_id), "profile")
    prefs = item.value if item else {"tone": "concise"}
    runtime.stream_writer({"event": "prefs_loaded", "tenant": ctx.tenant_id})
    return {"preferences": prefs}

builder = StateGraph(WorkflowState, context_schema=AppContext)
builder.add_node("load_prefs", load_prefs)
builder.add_edge(START, "load_prefs")
builder.add_edge("load_prefs", END)
graph = builder.compile(store=InMemoryStore())
```

- Using `@dataclass(frozen=True)` guarantees nodes cannot accidentally mutate shared context across parallel tasks in the same superstep.
- Notice `load_prefs` accesses `runtime.context`, `runtime.store`, and `runtime.stream_writer` cleanly from one unified object.

## 9. Step-by-Step Implementation

1. Define an immutable `@dataclass(frozen=True)` (or Pydantic model) for per-run dependencies, tenant identifiers, and feature flags.
2. Pass `context_schema=MyContext` when instantiating `StateGraph`.
3. Add `runtime: Runtime[MyContext]` only to nodes that actually need context, store, or custom streaming.
4. Keep `config={"configurable": {"thread_id": "..."}}` reserved for checkpoint/thread identity.
5. Compile the graph with `store=InMemoryStore()` (or a persistent Postgres store in production).
6. Call `graph.invoke(input, config=..., context=MyContext(...))` (or `stream(..., stream_mode=["values", "custom"])`).

## 10. Practical Examples

See the complete offline runnable script at [`code/01_runtime_context.py`](./code/01_runtime_context.py), which demonstrates:

1. Declaring a frozen `TenantContext` dataclass with `context_schema=TenantContext`.
2. Isolating multi-tenant preferences inside `InMemoryStore` via `runtime.store`.
3. Applying tier-specific policy logic (`"free"` vs. `"enterprise"`) dynamically from `runtime.context`.
4. Emitting telemetry events using `runtime.stream_writer` during `stream(..., stream_mode=["updates", "custom"])`.

## 11. Expected Output

> **Note:** Output below is **illustrative** (`langgraph` is not preinstalled in this audit environment).

```text
=== 1. Free Tenant Run ===
Result: [acme-free] tone=brief | limit=2 | features=['basic']

=== 2. Enterprise Tenant Run (with Custom Stream Events) ===
Custom events: [{'event': 'prefs_loaded', 'tenant': 'globex-ent', 'tier': 'enterprise'}, {'event': 'policy_applied', 'limit': 10}]
Result: [globex-ent] tone=detailed | limit=10 | features=['basic', 'audit', 'sso']
All runtime context assertions passed.
```

## 12. Real-World Applications

- **Multi-Tenant SaaS Agents:** Inject `tenant_id`, RBAC scopes, and per-tenant LLM endpoints safely without leaking them into saved conversation history.
- **A/B Testing & Feature Flags:** Toggle prompt versions, retrieval top-k, or tool permissions per request via `context`.
- **Clean Dependency Injection for Tests:** Swap live HTTP/SQL clients in `runtime.context` with deterministic in-memory fakes during CI.
- **Cross-Thread Personalization:** Pair `runtime.context.user_id` with `runtime.store` to load durable user preferences across unrelated `thread_id`s.

## 13. Advantages & Limitations

**Advantages**
- Strongly typed, IDE-friendly, and self-documenting compared to untyped `config["configurable"]` dicts.
- Supports non-serializable live dependencies (clients, callbacks, pools) without breaking checkpointing.
- Automatically propagates into subgraphs and parallel branches.

**Limitations**
- Context is **not** persisted in checkpoints; when resuming a paused interrupt or replaying via time travel, callers must supply `context=` again.
- Mutating non-frozen context objects inside parallel nodes causes subtle race conditions.
- Requires `langgraph>=1.0.0` (older `0.x` tutorials still show `config_schema` / `RunnableConfig`).

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Using deprecated `config_schema=` | Deprecation warnings or mismatch with `runtime.context` | Switch to `StateGraph(State, context_schema=Ctx)` and `context=` at invoke time. |
| Putting secrets/API clients in `state` | Checkpoint serialization failure or leaked credentials | Move them to `context_schema` (`runtime.context`). |
| Forgetting `context=` when resuming via `Command(resume=...)` | `AttributeError` or `None` on `runtime.context` | Always pass `context=` on resume and time-travel calls too. |
| Using mutable `dict`/list attributes on `context` | Cross-branch mutation bugs inside parallel supersteps | Use `@dataclass(frozen=True)` and immutable tuples/frozensets. |
| Naming the node parameter `rt` instead of `runtime` | TypeError or `runtime` not injected | Use the exact parameter name `runtime: Runtime[Ctx]`. |

## 15. Best Practices

- **Decide cleanly where data belongs:**
  - `state` = evolving, checkpointed workflow data.
  - `context` = immutable per-call dependencies, tenant/user identity, feature flags.
  - `store` = durable cross-thread memory/preferences.
  - `config["configurable"]` = checkpoint identifiers (`thread_id`, `checkpoint_id`).
- **Make context immutable** (`@dataclass(frozen=True)`).
- **Avoid global singletons for tenant state**—always scope `store` namespaces by `runtime.context.tenant_id`.

## 16. Comparison with Related Concepts

| Carrier | Checkpointed? | Shared Across Threads? | Typed? | Best For |
| :--- | :---: | :---: | :---: | :--- |
| **`state`** | **Yes** | No (per `thread_id`) | Yes (`TypedDict`/Pydantic) | Messages, drafts, intermediate outputs |
| **`runtime.context`** | **No** | No (per call) | **Yes (`context_schema`)** | Tenant ID, feature flags, API clients |
| **`runtime.store`** | Separate DB | **Yes** | Namespace + JSON | Long-term user memory, global KB |
| **`config["configurable"]`** | Metadata only | No | Untyped dict | `thread_id`, `checkpoint_id`, tracing tags |
| **Legacy `config_schema`** | Metadata only | No | Partial | Avoid in new `langgraph>=1.0.0` code |

## 17. Key Takeaways

1. Use `StateGraph(State, context_schema=Ctx)` and `runtime: Runtime[Ctx]` (`langgraph.runtime`) for typed dependency injection in `>=1.0.0`.
2. Pass `context=...` on **every** invocation, including interrupt resumes and time-travel replays.
3. `runtime` cleanly bundles `runtime.context`, `runtime.store`, and `runtime.stream_writer`.
4. Never put credentials, DB pools, or transient feature flags into checkpointed `state`.
5. Keep context dataclasses `frozen=True` for thread-safe parallel supersteps.

## 18. Interview Questions & Answers

1. **Q: How do you decide whether a field belongs in `state`, `runtime.context`, or `runtime.store`?**
   **A:** Put evolving, thread-scoped workflow data that should be checkpointed in `state`; put immutable per-invocation dependencies, tenant IDs, feature flags, and non-serializable clients in `runtime.context`; put durable data shared across multiple threads (like user preferences) in `runtime.store`.

2. **Q: What replaced `config_schema` in LangGraph `>=1.0.0`?**
   **A:** `context_schema` on `StateGraph`, paired with `context=...` on `invoke`/`stream` and `runtime: Runtime[Context]` (from `langgraph.runtime`) in node signatures.

3. **Q: What happens to `runtime.context` when a graph pauses at an `interrupt()` and resumes later?**
   **A:** `runtime.context` is intentionally *not* checkpointed. When resuming with `Command(resume=...)`, the caller must pass the `context=` argument again (which also allows updated credentials or refreshed DB clients on resume).

4. **Q: Why should `TenantContext` be declared with `@dataclass(frozen=True)`?**
   **A:** Because parallel nodes in a superstep share the same `runtime.context` object. Freezing it prevents accidental side-effect mutations across concurrent branches.

5. **Q: How can a deeply nested helper function access the store or config without passing `runtime` through five layers?**
   **A:** LangGraph provides context-var helpers in `langgraph.config` (`get_store()`, `get_config()`, `get_stream_writer()`), though passing `runtime` explicitly is cleaner for unit testing and readability.

## 19. Official Documentation & References

- [Use Graph API — Runtime Context](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Persistence — Store & Checkpointer](https://docs.langchain.com/oss/python/langgraph/persistence)
- [Streaming](https://docs.langchain.com/oss/python/langgraph/streaming)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
