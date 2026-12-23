# Notes — Thread Management

> Module: **08 — Memory & Persistence** | Topic: **04 — Thread Management**

## 1. Introduction

In real applications, a single LangGraph deployment serves thousands of users, each running dozens of independent chats or background jobs. **Thread management** is how you organize, isolate, authorize, inspect, and clean up those concurrent executions cleanly.

## 2. What Is the Concept?

A **thread** is an isolated timeline of checkpoints addressed by `config["configurable"]["thread_id"]`. LangGraph also maintains an internal `checkpoint_ns` (checkpoint namespace) string to isolate parent graph checkpoints from subgraph checkpoints sharing the same `thread_id`.

Crucially, **`thread_id` is not `user_id`**:
- One `user_id` may own many `thread_id` values (e.g., separate chat tabs, support tickets, or workflow runs).
- Cross-thread personalization belongs in the `Store` keyed by `user_id`; active execution history belongs in the checkpointer keyed by `thread_id`.

## 3. Why It Is Important

- **Security & isolation:** Prevents one user from accidentally reading or mutating another user's conversation history.
- **UI navigation:** Users expect a sidebar listing their past conversations, titles, and timestamps.
- **Cost & compliance:** Completed or expired threads must be deleted for GDPR/CCPA requests and database cost control.
- **Concurrency safety:** Properly scoped `thread_id` values prevent interleaved state corruption across parallel jobs.

## 4. Core Concepts & Terminology

| Term | Description |
| :--- | :--- |
| **`thread_id`** | Caller-supplied string identifying a single conversation/workflow timeline. |
| **`checkpoint_ns`** | Internal string (`""` for root graph) isolating subgraph checkpoints inside a thread. |
| **Thread Registry** | Application-level table/index mapping `user_id` / `tenant_id` → owned `thread_id` values + metadata (title, updated_at, status). |
| **Empty Snapshot** | `get_state()` on an unknown or deleted `thread_id` returns a `StateSnapshot` with `values == {}` and `next == ()`. |
| **`delete_thread(thread_id)`** | Checkpointer method that permanently removes all checkpoints and writes for a thread. |

## 5. How It Works Internally

1. Every checkpoint key stored by LangGraph is logically indexed by `(thread_id, checkpoint_ns, checkpoint_id)`.
2. When you invoke a graph with `thread_id="acme:alice:billing-101"`, reads and writes touch only rows matching that exact `thread_id`.
3. Concurrent requests on *different* `thread_id` values never contend for the same checkpoint head.
4. Concurrent writes to the *same* `thread_id` should be serialized or guarded (e.g., optimistic locking / per-thread queue) because both read the same parent checkpoint and the second could overwrite or race with the first.
5. Calling `checkpointer.delete_thread(thread_id)` purges checkpoints and pending writes strictly for that `thread_id`, leaving sibling threads untouched.

## 6. Architecture & Execution Flow

```mermaid
flowchart TB
    A["Request (tenant, user, session)"] --> Auth{"Verify ownership in<br/>Thread Registry"}
    Auth -->|Allowed| G["Compiled StateGraph"]
    Auth -->|Denied| E["403 Forbidden"]
    subgraph CP["Checkpointer Storage"]
        T1["acme:alice:billing-101"]
        T2["acme:alice:shipping-202"]
        T3["acme:bob:refund-303"]
    end
    G --> T1
    G --> T2
    G --> T3
```

## 7. Important APIs, Classes, Methods & Parameters

| API / Method | Purpose |
| :--- | :--- |
| `config={"configurable": {"thread_id": "..."}}` | Routes execution/inspection to a specific thread. |
| `graph.get_state(config)` | Fetches latest `StateSnapshot`; returns `values == {}` if absent. |
| `graph.get_state_history(config)` | Iterates all snapshots for the thread; empty list if absent/deleted. |
| `checkpointer.delete_thread(thread_id)` | Deletes all checkpoints and writes belonging to `thread_id`. |
| `checkpointer.list(config)` | Low-level checkpoint iterator (supports filtering/limits on checkpointer implementations). |

## 8. Syntax & Code Explanations

```python
def make_thread_id(tenant: str, user_id: str, session: str) -> str:
    return f"{tenant}:{user_id}:{session}"

tid = make_thread_id("acme", "alice", "billing-101")
config = {"configurable": {"thread_id": tid}}

# Inspect active state
snap = graph.get_state(config)
if not snap.values:
    print("New or deleted thread")

# Permanently delete thread data (e.g., GDPR deletion)
checkpointer.delete_thread(tid)
```

Pairing a structured `thread_id` convention with an explicit **ownership registry table** gives you both readable debugging IDs and enforceable access control.

## 9. Step-by-Step Implementation

1. Define a deterministic or UUID-based `thread_id` generator scoped by tenant/user.
2. Maintain an application `ThreadRegistry` (in Postgres/Redis in production) storing `owner`, `thread_id`, `title`, and `last_active_at`.
3. Authorize every incoming request against the registry *before* calling `graph.invoke()` or `graph.get_state()`.
4. Inspect state per thread using `get_state({"configurable": {"thread_id": tid}})`.
5. Implement deletion by calling `checkpointer.delete_thread(tid)` and removing the registry entry.

## 10. Practical Example

See [`code/01_thread_management.py`](./code/01_thread_management.py). It creates three multi-tenant threads (`acme:alice:billing-101`, `acme:alice:shipping-202`, `acme:bob:refund-303`), verifies independent event accumulation, deletes only Alice's billing thread, and asserts sibling and Bob threads remain completely intact.

## 11. Expected Output

> **Note (Illustrative Output):** `langgraph` is not preinstalled in this audit environment; output below illustrates execution under `langgraph>=1.0.0`.

```text
Alice billing events: ['invoice-requested', 'ack:acme:alice:billing-101:1', 'invoice-sent', 'ack:acme:alice:billing-101:3']
Alice shipping events: ['label-created', 'ack:acme:alice:shipping-202:1']
Thread management assertions passed.
```

## 12. Real-World Applications

- **Multi-chat AI UIs** displaying sidebar thread lists per authenticated user.
- **Ticketing / case-management agents** mapping each support ticket ID 1:1 to a thread.
- **Background workflow engines** assigning each batch job a fresh `thread_id` so retries remain idempotent.
- **Compliance erasure pipelines** purging specific customer sessions upon request.

## 13. Advantages & Limitations

**Advantages**
- Built-in strong isolation across concurrent users and sessions.
- Clean deletion API (`delete_thread`) for retention policies.
- Works seamlessly with subgraphs via `checkpoint_ns`.

**Limitations**
- Checkpointers do not enforce authentication/RBAC—your application layer must verify that `user_id` owns `thread_id`.
- Checkpointers are optimized for loading *one* thread's state, not full-text search across all threads' titles (keep searchable metadata in an app DB table).
- Simultaneous requests mutating the same `thread_id` need application-level locking or queuing.

## 14. Common Mistakes & Troubleshooting

- **Trusting a client-supplied `thread_id` without checking ownership:** Serious IDOR security vulnerability! Always validate ownership server-side.
- **Using `user_id` directly as `thread_id`:** Forces every user into one giant endless thread; breaks "New Chat" UX and bloats context.
- **Assuming `delete_thread()` also deletes `Store` memories:** It only removes checkpoints; delete long-term store entries separately if performing full user erasure.
- **Leaving `checkpoint_ns` unset when debugging subgraphs:** Pass `subgraphs=True` to `get_state(config, subgraphs=True)` to inspect nested subgraph state.

## 15. Best Practices

- Generate unguessable UUIDs (optionally prefixed with tenant/env) for public-facing `thread_id` values.
- Keep an app-level threads table for fast listing, search, pinning, archiving, and RBAC checks.
- Enforce per-thread concurrency limits (e.g., reject/queue overlapping runs on the same `thread_id`).
- Define explicit TTL archival/deletion policies for stale threads.

## 16. Comparison with Related Concepts

| Identifier | Scope | Controlled By | Primary Purpose |
| :--- | :--- | :--- | :--- |
| **`thread_id`** | One conversation/run | Application caller | Short-term state isolation |
| **`checkpoint_ns`** | Parent vs. subgraph | LangGraph runtime | Nested graph snapshot isolation |
| **`checkpoint_id`** | One superstep snapshot | LangGraph runtime | Time-travel & replay pointer |
| **`user_id` (in `context`)** | All threads of a user | Application auth | Long-term `Store` namespace scoping |

## 17. Key Takeaways

- Always separate `user_id` (who is calling) from `thread_id` (which session they are in).
- Authorize `thread_id` ownership in your application layer before invoking LangGraph.
- Pair the checkpointer with a lightweight thread metadata registry for UI listings and TTL cleanup.
- Remember that `delete_thread()` clears checkpoints only—not long-term `Store` data.

## 18. Interview Questions & Answers

1. **Q: Why shouldn't you use `user_id` as `thread_id` in a chat application?**  
   **A:** It prevents users from having multiple separate conversations, forces unbounded history growth, and makes deleting one chat without wiping all history impossible.

2. **Q: How do you protect against one user passing another user's `thread_id` to your API?**  
   **A:** Store `(thread_id, owner_user_id, tenant_id)` in an application registry table and verify ownership against the authenticated session token before calling `graph.invoke()`, `get_state()`, or `delete_thread()`.

3. **Q: What happens when two HTTP requests invoke the exact same `thread_id` simultaneously?**  
   **A:** Both can load the same latest checkpoint and race when committing updates, leading to lost turns or confusing interleaving. Serialize runs per `thread_id` with a lock, queue, or run status check.

4. **Q: What does `checkpoint_ns` do?**  
   **A:** It namespaces checkpoints belonging to subgraphs inside a parent thread so parent and nested graph states never collide.

5. **Q: What must a GDPR "delete my data" endpoint call in LangGraph?**  
   **A:** Both `checkpointer.delete_thread(tid)` for every owned thread (plus removing registry records) **and** `store.delete(...)` for every key under the user's long-term memory namespaces.

## 19. Official Documentation & References

- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Add Memory Guide](https://docs.langchain.com/oss/python/langgraph/add-memory)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)
