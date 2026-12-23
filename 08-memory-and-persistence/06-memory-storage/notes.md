# Notes — Memory Storage

> Module: **08 — Memory & Persistence** | Topic: **06 — Memory Storage**

## 1. Introduction

Once an agent moves beyond single-thread memory, the quality of its recall depends on how cleanly its long-term data is organized. **Memory storage** in LangGraph revolves around the `BaseStore` interface—a structured, namespaced JSON key-value store designed for safe multi-tenant storage, filtering, and optional vector indexing.

## 2. What Is the Concept?

Every entry in a LangGraph `BaseStore` is addressed by two parts:
1. **Namespace (`tuple[str, ...]`):** A hierarchical folder path (e.g., `("acme", "alice", "notes")`).
2. **Key (`str`):** A unique identifier inside that namespace (e.g., `"note-1"` or a UUID).

The stored **value** is a JSON-serializable `dict[str, Any]`. LangGraph automatically attaches `created_at` and `updated_at` timestamps inside the returned `Item` wrapper.

## 3. Why It Is Important

- **Multi-tenant safety:** Structuring namespaces as `(tenant_id, user_id, domain)` prevents accidental cross-tenant leakage during prefix scans.
- **Queryability:** `store.search()` supports both exact metadata filters (`filter={...}`) and semantic vector queries (`query=...`).
- **Predictable promotion path:** Write your graph against `BaseStore` using `InMemoryStore` in tests, then swap to `PostgresStore` in production with zero node rewrites.
- **Discoverability:** `list_namespaces(prefix=...)` enables cleanup jobs, migrations, and admin export tools.

## 4. Core Concepts & Terminology

| Term | Description |
| :--- | :--- |
| **Namespace Tuple** | Ordered `tuple[str, ...]` acting like a directory hierarchy (must be strings, never containing `.` ambiguity issues like flat strings). |
| **Key** | Unique string identifying one JSON document inside a namespace. |
| **Upsert (`put`)** | Inserts a new document or completely replaces the existing document at `(namespace, key)`. |
| **Metadata Filter (`filter`)** | Dictionary of field equality / operator checks applied during `store.search()`. |
| **Prefix Scan** | Searching `("acme", "alice")` matches records inside `("acme", "alice", "notes")` and `("acme", "alice", "preferences")`. |
| **`list_namespaces`** | Lists existing namespace tuples matching optional `prefix`, `suffix`, `max_depth`, `limit`, and `offset`. |

## 5. How It Works Internally

1. `InMemoryStore` maintains nested in-memory dictionaries keyed by `(namespace, key)` along with optional embedding vectors.
2. `PostgresStore` stores items in PostgreSQL tables (`store`, `store_migrations`, and `store_vectors` when indexed with `pgvector`), enforcing primary keys on `(prefix, key)`.
3. `store.put(ns, key, value)` serializes `value` as JSON, stamps `updated_at`, and (if an `IndexConfig` is configured) computes embeddings for indexed `fields`.
4. `store.search(ns_prefix, filter=..., query=..., limit=..., offset=...)` filters candidates by namespace prefix and JSON predicates, ranks by similarity if `query` is set, and returns paginated `SearchItem` instances.

## 6. Architecture & Execution Flow

```mermaid
flowchart TB
    Root["Root Store"]
    Root --> T["('acme',)"]
    T --> A["('acme', 'alice')"]
    T --> B["('acme', 'bob')"]
    A --> AN["('acme', 'alice', 'notes')<br/>note-1, note-2, note-3"]
    A --> AP["('acme', 'alice', 'preferences')<br/>theme"]
    B --> BN["('acme', 'bob', 'notes')<br/>note-1"]
```

## 7. Important APIs, Classes, Methods & Parameters

| Method | Signature Highlights | Behavior |
| :--- | :--- | :--- |
| `store.put(namespace, key, value, *, index=...)` | `namespace: tuple[str, ...]`, `key: str`, `value: dict` | Idempotent upsert; optional `index=False` skips embedding for that record. |
| `store.get(namespace, key)` | Returns `Item \| None` | O(1) exact lookup. |
| `store.search(namespace_prefix, *, query=None, filter=None, limit=10, offset=0)` | Prefix + optional vector query + JSON filter | Returns `list[SearchItem]`. |
| `store.delete(namespace, key)` | Removes document | Safe no-op if missing. |
| `store.list_namespaces(*, prefix=None, suffix=None, max_depth=None, limit=100, offset=0)` | Discovers active namespaces | Useful for audits & GDPR erasure. |
| `store.batch(ops)` / `await store.abatch(ops)` | Executes multiple `GetOp`/`PutOp`/`SearchOp`/`ListNamespacesOp` | Reduces round trips in high-throughput backends. |

## 8. Syntax & Code Explanations

```python
store = InMemoryStore()
ns = ("acme", "alice", "notes")

store.put(ns, "note-1", {"title": "Postgres tuning", "category": "ops", "active": True})
store.put(ns, "note-2", {"title": "Old checklist", "category": "ops", "active": False})

active_ops = store.search(ns, filter={"category": "ops", "active": True}, limit=10)
# Returns only note-1

namespaces = store.list_namespaces(prefix=("acme", "alice"))
# Contains ("acme", "alice", "notes") — never ("acme", "bob", ...)
```

Using tuple namespaces avoids string-delimiter bugs (like `"acme_alice"` accidentally matching `"acme_alice2"`).

## 9. Step-by-Step Implementation

1. Define a namespace convention documenting every segment position: `(tenant_id, user_id, record_type)`.
2. Decide which record types use singleton keys (`"profile"`, `"theme"`) vs. generated IDs (`"note-1"`, UUID).
3. Put representative JSON documents including filterable metadata fields (`category`, `active`, `schema_version`).
4. Query with `store.search(ns, filter={...}, limit=...)` inside a node accessing `runtime.store`.
5. Use `list_namespaces(prefix=...)` for discovery and `delete(ns, key)` for removals.

## 10. Practical Example

See [`code/01_memory_storage.py`](./code/01_memory_storage.py). It sets up multi-tenant namespaces for Alice and Bob, runs `put`, `get`, `list_namespaces(prefix=("acme", "alice"))`, executes a LangGraph node filtering `{"category": "ops", "active": True}`, and deletes `note-3`.

## 11. Expected Output

> **Note (Illustrative Output):** `langgraph` is not preinstalled in this audit environment; output below illustrates execution under `langgraph>=1.0.0`.

```text
Alice namespaces: [('acme', 'alice', 'notes'), ('acme', 'alice', 'preferences')]
Alice active ops notes: ['Postgres tuning']
Memory storage assertions passed.
```

## 12. Real-World Applications

- **Multi-tenant SaaS copilots** isolating customer knowledge bases strictly by `(org_id, workspace_id, ...)`.
- **User preference centers** combining singleton config keys with searchable saved items.
- **Agent tool caches** storing structured API responses under a TTL/metadata filter.
- **Audit & compliance exporters** enumerating all data for a user via `list_namespaces(prefix=...)`.

## 13. Advantages & Limitations

**Advantages**
- Clean tuple-based hierarchy avoids delimiter collision bugs.
- Supports both exact KV access and filtered search in one API.
- `batch()` / `abatch()` minimizes database round trips.

**Limitations**
- `InMemoryStore` lacks disk durability and restarts blank.
- Very deep or inconsistent namespace schemas complicate querying and migrations.
- Not a replacement for analytical OLAP databases (keep aggregations/joins in Postgres app tables).

## 14. Common Mistakes & Troubleshooting

- **String concatenation instead of tuples:** Always pass `("acme", "alice")`, not `"acme/alice"`.
- **Single-element tuple typo:** Write `("docs",)` with the trailing comma—`("docs")` is a plain `str`!
- **Forgetting `limit` on `search()`:** Defaults to `limit=10`; pass a higher limit or paginate with `offset` when you expect more records.
- **Using arbitrary non-JSON types:** Sets, custom objects, or unserialized datetimes fail on `PostgresStore` JSON encoding; convert to lists/ISO strings first.

## 15. Best Practices

- Standardize namespace builders in one module (e.g., `def user_notes_ns(tenant: str, user: str) -> tuple[str, ...]:`).
- Include a `"schema_version"` field in long-lived JSON documents to ease future migrations.
- Use `index=False` on `store.put()` for pure config/metadata records that do not need embedding computation.
- Always derive `tenant_id` and `user_id` from verified auth context—never from untrusted LLM output.

## 16. Comparison with Related Concepts

| Backend | Persistence | Search Capabilities | Best For |
| :--- | :--- | :--- | :--- |
| **`InMemoryStore`** | RAM only | Prefix + filter + in-memory cosine vector search | Tests, notebooks, local dev |
| **`PostgresStore`** | ACID PostgreSQL | Prefix + JSONB filter + `pgvector` similarity | Production multi-replica deployments |
| **Checkpointer** | Thread-scoped snapshots | Thread/history navigation only | Active execution & time travel |

## 17. Key Takeaways

- Store addresses are `(namespace_tuple, key)` → JSON `dict`.
- Always use trailing commas for 1-tuples: `("global",)`.
- Filter structured metadata directly with `filter={...}` and discover trees with `list_namespaces(prefix=...)`.
- Build namespace tuples strictly from trusted runtime `context_schema` values.

## 18. Interview Questions & Answers

1. **Q: Why does LangGraph represent namespaces as tuples of strings instead of slash-delimited strings?**  
   **A:** Tuples prevent delimiter collisions and ambiguous prefix matches (e.g., `"user_1"` accidentally prefix-matching `"user_10"`).

2. **Q: What is the classic Python bug when passing a one-segment namespace to `store.put()`?**  
   **A:** Writing `("docs")` instead of `("docs",)` passes a `str` instead of a `tuple[str, ...]`.

3. **Q: How can you reduce database latency when reading/writing 10 store items in a single step?**  
   **A:** Use `store.batch()` (sync) or `await store.abatch()` (async) to group operations instead of issuing 10 sequential calls.

4. **Q: When would you pass `index=False` to `store.put()` on an indexed store?**  
   **A:** For purely structural items (like theme settings or feature flags) that are only retrieved by exact `get()` and don't benefit from embedding API cost.

5. **Q: Should an agent tool accept `user_id` as an LLM-generated tool argument to build the namespace?**  
   **A:** No—that risks prompt-injection cross-user data access. Inject `user_id` from trusted `Runtime[Context]`.

## 19. Official Documentation & References

- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Add Memory Guide](https://docs.langchain.com/oss/python/langgraph/add-memory)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)
