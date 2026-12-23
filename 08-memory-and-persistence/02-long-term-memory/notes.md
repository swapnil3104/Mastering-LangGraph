# Notes — Long-Term Memory

> Module: **08 — Memory & Persistence** | Topic: **02 — Long-Term Memory**

## 1. Introduction

Users expect intelligent assistants to remember preferences, facts, and past decisions *tomorrow*—even after opening a brand-new conversation thread. Checkpointers alone cannot do that because checkpoints are scoped strictly to one `thread_id`. **Long-term memory** solves this with LangGraph's `Store` interface (`BaseStore`).

## 2. What Is the Concept?

A LangGraph **Store** is a namespaced JSON document database shared across all threads of a compiled graph. Nodes (and tools) receive the active store via `runtime.store` when you declare `runtime: Runtime[Context]` in the node signature and compile with `store=...`.

In cognitive architecture terms, long-term memory is commonly grouped into three patterns:
- **Semantic memory:** Durable facts and user profiles (e.g., preferred language, role, allergies).
- **Episodic memory:** Examples of past interactions or decisions used as few-shot guidance.
- **Procedural memory:** Editable instructions or system prompt rules refined over time.

## 3. Why It Is Important

- **Personalization across sessions:** User preferences persist even when users clear or start new chats.
- **Organizational knowledge sharing:** Shared namespaces (e.g., `("team", org_id, "playbooks")`) let multiple users and agents reuse learned procedures.
- **Lean context windows:** Instead of stuffing every old chat into one giant thread, store distilled facts and fetch only what matters for the current turn.
- **Strict privacy boundaries:** Hierarchical namespace tuples cleanly isolate one user's or tenant's memories from another's.

## 4. Core Concepts & Terminology

| Term | Meaning |
| :--- | :--- |
| **`BaseStore`** | Abstract LangGraph interface defining `put`, `get`, `search`, `delete`, and `list_namespaces`. |
| **`InMemoryStore`** | Process-local store ideal for tests and demos. |
| **`PostgresStore`** | Durable PostgreSQL-backed store (supports pgvector indexing for semantic search). |
| **Namespace** | A `tuple[str, ...]` acting like a folder path (e.g., `("users", "alice", "preferences")`). |
| **`Item` / `SearchItem`** | Returned wrapper carrying `.namespace`, `.key`, `.value`, `.created_at`, `.updated_at` (and `.score` on vector search). |
| **`context_schema`** | Dataclass/TypedDict passed to `StateGraph(..., context_schema=...)` for typed run-scoped data like `user_id`. |
| **`Runtime[Context]`** | Injected node argument providing `.context` and `.store` cleanly without polluting persisted graph state. |

## 5. How It Works Internally

1. You create a store (`InMemoryStore()` or `PostgresStore.from_conn_string(...)`) and pass it to `builder.compile(checkpointer=checkpointer, store=store)`.
2. At runtime, the caller supplies `context=UserContext(user_id="alice")` alongside `config={"configurable": {"thread_id": "..."}}`.
3. When LangGraph invokes any node accepting `runtime: Runtime[UserContext]`, it injects both `runtime.context` and `runtime.store`.
4. Writes via `runtime.store.put(namespace, key, value)` persist immediately—independent of thread checkpoints—so even a brand-new `thread_id` sees the updated value on the next call.
5. `runtime.store.get()` returns an `Item | None`, while `runtime.store.search()` returns matching `SearchItem` records under a namespace prefix.

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    T1["Thread 1<br/>thread_id=alice-thread-1"] --> G["StateGraph<br/>context_schema=UserContext"]
    T2["Thread 2<br/>thread_id=alice-thread-2"] --> G
    G -->|"put(('users','alice','preferences'), 'communication', ...)"| S[("BaseStore<br/>InMemoryStore / PostgresStore")]
    S -->|"get(('users','alice','preferences'), 'communication')"| G
    G <-->|"short-term snapshots"| CP[("Checkpointer")]
```

## 7. Important APIs, Classes, Methods & Parameters

| API / Method | Signature / Usage | Notes |
| :--- | :--- | :--- |
| `InMemoryStore` | `InMemoryStore(index=None)` | Dev/test store with optional vector index. |
| `PostgresStore.from_conn_string` | `with PostgresStore.from_conn_string(uri) as store:` | Call `store.setup()` once to create tables. |
| `StateGraph(..., context_schema=...)` | `StateGraph(MessagesState, context_schema=UserContext)` | Preferred LangGraph `>=1.0.0` typed context API. |
| `runtime.store.put(ns, key, value)` | Upserts a JSON-serializable `dict` | Overwrites existing key atomically. |
| `runtime.store.get(ns, key)` | Returns `Item \| None` | Exact namespace + key lookup. |
| `runtime.store.search(ns_prefix, *, query=None, filter=None, limit=10)` | Returns `list[SearchItem]` | Prefix + optional metadata filter / vector query. |
| `runtime.store.delete(ns, key)` | Removes a single key | Idempotent if key does not exist. |

## 8. Syntax & Code Explanations

```python
from dataclasses import dataclass
from langgraph.graph import MessagesState, StateGraph, START, END
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore

@dataclass(frozen=True)
class UserContext:
    user_id: str

def memory_node(state: MessagesState, runtime: Runtime[UserContext]):
    ns = ("users", runtime.context.user_id, "preferences")
    item = runtime.store.get(ns, "communication")
    if item is None:
        runtime.store.put(ns, "communication", {"style": "concise"})
    return {"messages": []}

builder = StateGraph(MessagesState, context_schema=UserContext)
builder.add_node("memory_node", memory_node)
builder.add_edge(START, "memory_node")
builder.add_edge("memory_node", END)
graph = builder.compile(store=InMemoryStore())
```

Using `context_schema` + `Runtime[UserContext]` guarantees type safety and prevents user IDs from being duplicated inside checkpointed message state.

## 9. Step-by-Step Implementation

1. Define a frozen `@dataclass` representing static runtime metadata (for example `UserContext(user_id: str)`).
2. Design a predictable namespace convention (e.g., `("users", user_id, "preferences")` or `(tenant_id, user_id, "memories")`).
3. Create `builder = StateGraph(MessagesState, context_schema=UserContext)`.
4. Write nodes accepting `runtime: Runtime[UserContext]` and assert `runtime.store is not None`.
5. Implement read-before-answer and explicit write/upsert paths using `get()` and `put()`.
6. Compile with both `checkpointer` and `store`, then test two separate `thread_id` values for the same user and one for a different user.

## 10. Practical Example

See [`code/01_long_term_memory.py`](./code/01_long_term_memory.py). Alice saves `"concise bullet summaries"` on `alice-thread-1`, opens a brand-new `alice-thread-2` (fresh 2-message short-term history), and the agent still recalls her preference—while `bob-thread-1` cannot see it.

## 11. Expected Output

> **Note (Illustrative Output):** `langgraph` is not preinstalled in this audit environment, so this output illustrates what the script prints under `langgraph>=1.0.0`.

```text
Alice thread 1: Saved preference for alice: concise bullet summaries.
Alice thread 2: Recalled preference for alice: concise bullet summaries.
Bob thread 1:   No long-term preferences saved yet for bob.
Long-term memory assertions passed.
```

## 12. Real-World Applications

- **Personal AI assistants** recalling tone, timezone, formatting, and recurring commitments across weeks.
- **Enterprise copilots** isolating per-tenant policies and per-user preferences securely.
- **Support agents** saving resolved-issue summaries (episodic memory) to accelerate future escalations.
- **Self-improving agents** updating system instruction snippets (procedural memory) from user feedback.

## 13. Advantages & Limitations

**Advantages**
- Decouples durable facts from transient chat transcripts.
- Namespace tuples provide simple multi-tenant isolation.
- Uniform API across `InMemoryStore` and `PostgresStore`.

**Limitations**
- Unlike checkpointed state, store writes are *not* automatically rolled back when you time-travel/fork a thread checkpoint.
- Updating memory *in the hot path* adds latency if an LLM extracts facts on every turn—consider background/post-turn updates for heavy extraction.
- Requires disciplined namespace design to avoid collisions or orphaned records.

## 14. Common Mistakes & Troubleshooting

- **`runtime.store` is `None`:** Forgot to pass `store=...` to `builder.compile()`.
- **Passing `user_id` via unvalidated dict:** Prefer `context_schema=UserContext` + `context=UserContext(...)` instead of legacy `config_schema` / untyped `configurable`.
- **Flat namespace collisions:** Storing everyone under `("preferences",)` with key `"theme"` lets users overwrite each other—always include `user_id` (and `tenant_id` for SaaS).
- **Assuming `put()` merges dicts:** `store.put()` replaces the entire JSON value for that key; read-modify-write if updating a single field.

## 15. Best Practices

- Combine a **checkpointer** (active thread) with a **store** (durable cross-thread facts).
- Keep keys deterministic for singletons (e.g., `"profile"`) and use UUIDs for append-only episodic memories.
- Validate user-derived namespace segments (no empty strings or wildcard characters).
- Provide explicit deletion endpoints/jobs to honor privacy and GDPR right-to-erasure requests.

## 16. Comparison with Related Concepts

| Feature | Short-Term Checkpointer | Long-Term Store | RAG Vector DB |
| :--- | :--- | :--- | :--- |
| **Scope** | Single thread | Cross-thread, scoped by namespace | Shared corpus |
| **Read Pattern** | Automatic per run | Explicit `get`/`search` | Retrieval tool/node |
| **Mutable by Agent?** | Via state updates | Yes (`put`/`delete`) | Typically read-only |
| **Time Travel** | Yes (immutable snapshots) | No (current state only) | No |

## 17. Key Takeaways

- Use `InMemoryStore` / `PostgresStore` for any knowledge that must outlive a single `thread_id`.
- LangGraph `>=1.0.0` recommends `context_schema` + `Runtime[Context]` to inject `runtime.store` and `runtime.context`.
- Namespaces are the primary isolation boundary for multi-user memory.
- Remember that `store.put()` is an upsert that replaces the entire value stored at `(namespace, key)`.

## 18. Interview Questions & Answers

1. **Q: Why does LangGraph have both a checkpointer and a store instead of just one database abstraction?**  
   **A:** Checkpointers persist immutable, step-by-step execution snapshots scoped to one `thread_id` (powering replay and HITL). Stores manage mutable, cross-thread application JSON documents scoped by namespaces.

2. **Q: How do you access a compiled graph's store inside a node in LangGraph `>=1.0.0`?**  
   **A:** Declare `runtime: Runtime[MyContext]` as a node parameter (with `context_schema=MyContext` on `StateGraph`) and read/write through `runtime.store`.

3. **Q: What happens to `store` entries if you rewind a thread to an earlier checkpoint using time travel?**  
   **A:** Store entries are unaffected because the store is independent of thread checkpoint history.

4. **Q: Distinguish semantic, episodic, and procedural long-term memory.**  
   **A:** Semantic = facts/profiles; episodic = past interaction examples/events; procedural = rules/instructions guiding how the agent behaves.

5. **Q: Does `store.put(ns, "profile", {"lang": "en"})` merge with an existing `{"theme": "dark"}` value?**  
   **A:** No. `put()` replaces the entire JSON document at `(ns, "profile")`. Merge manually after calling `get()` if needed.

## 19. Official Documentation & References

- [LangGraph Add Memory Guide](https://docs.langchain.com/oss/python/langgraph/add-memory)
- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)
