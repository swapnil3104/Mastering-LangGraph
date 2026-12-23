# Notes — Semantic Memory

> Module: **08 — Memory & Persistence** | Topic: **07 — Semantic Memory**

## 1. Introduction

Exact key lookups (`store.get()`) work great for singleton profiles like `"theme"`, but fail when an agent has hundreds of unstructured memories such as *"User is vegetarian and has a peanut allergy."* **Semantic memory** adds vector similarity search directly onto LangGraph's `BaseStore`, letting agents retrieve the most relevant facts for any natural-language query.

## 2. What Is the Concept?

When you initialize `InMemoryStore` or `PostgresStore` with an `index` configuration (`embed`, `dims`, and optional `fields`), LangGraph automatically:
1. Embeds the configured JSON fields whenever you call `store.put(ns, key, value)`.
2. Embeds your natural-language `query` whenever you call `store.search(ns, query="...", limit=k)`.
3. Ranks stored documents by vector similarity (exposing `.score` on each returned `SearchItem`), optionally pre-filtered by `filter={...}`.

## 3. Why It Is Important

- **Natural-language recall:** Queries like *"Recommend a safe dinner meal"* match memories mentioning *"vegetarian"* and *"peanut allergy"* even with zero overlapping words.
- **Scalable prompt size:** Inject only the top 2–5 relevant memories instead of dumping a user's entire history into every system prompt.
- **Single-database simplicity:** With `PostgresStore` + `pgvector`, checkpoints, structured JSON memories, and vector embeddings live together in PostgreSQL.
- **Hybrid precision:** Combine semantic relevance (`query`) with strict filters (`filter={"category": "travel"}`) and namespace isolation.

## 4. Core Concepts & Terminology

| Term | Description |
| :--- | :--- |
| **`IndexConfig` / `index` dict** | Configuration passed to a store: `embed` (embedding model or callable `list[str] -> list[list[float]]`), `dims` (vector length), and `fields` (JSON paths to embed). |
| **`fields=["text"]`** | Restricts embedding to specific JSON fields; default `["$"]` embeds the entire JSON document. |
| **`SearchItem.score`** | Similarity score returned when `query` is provided to `store.search()` (higher = closer match). |
| **Hybrid Search** | Combining namespace prefix + structured `filter={...}` + vector `query="..."`. |
| **Deterministic Fake Embedder** | An offline `list[str] -> list[list[float]]` function used in tests/CI so semantic recall tests require zero API keys or network access. |

## 5. How It Works Internally

1. **Write path (`put`):** LangGraph extracts the values matching `fields` (or `["$"]`), passes those strings to `embed()`, verifies each vector has length `dims`, and stores the vectors alongside the JSON payload (unless `index=False` is passed).
2. **Read path (`search` with `query`):** LangGraph embeds the `query` string into a vector of size `dims`, narrows candidates by `namespace_prefix` and `filter`, computes cosine similarity scores, sorts descending, and returns the top `limit` `SearchItem` records with `.score` populated.
3. **Production indexing:** `PostgresStore` leverages `pgvector` indexes (e.g., HNSW / IVFFlat) so similarity search remains fast across large tables.

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    W["store.put(ns, key, {'text': '...'})"] --> E["embed(fields)"]
    E --> V[("Vector Index<br/>(RAM / pgvector)")]
    Q["store.search(ns, query='...', filter={...})"] --> QE["embed([query])"]
    QE --> V
    V --> R["Top-K SearchItems<br/>sorted by .score"]
```

## 7. Important APIs, Classes, Methods & Parameters

| API / Parameter | Usage & Meaning |
| :--- | :--- |
| `InMemoryStore(index={"embed": fn, "dims": 8, "fields": ["text"]})` | Enables offline or provider-backed vector search in RAM. |
| `PostgresStore.from_conn_string(uri, index=IndexConfig(...))` | Enables durable `pgvector`-backed semantic search (requires `.setup()`). |
| `embed` | Either a LangChain `Embeddings` instance (e.g., `init_embeddings("openai:text-embedding-3-small")`) or a callable `list[str] -> list[list[float]]`. |
| `dims` | Exact vector dimension emitted by `embed` (must match every returned vector). |
| `fields` | Optional list of field paths to index (e.g., `["text"]`, `["summary", "tags"]`, or `["$"]`). |
| `store.put(ns, key, value, index=False)` | Skips embedding for non-semantic config items. |
| `store.search(ns, query=..., filter=..., limit=2)` | Performs semantic (or hybrid) search and sets `item.score`. |

## 8. Syntax & Code Explanations

```python
from langgraph.store.memory import InMemoryStore

store = InMemoryStore(
    index={
        "embed": deterministic_embed,  # or init_embeddings("openai:text-embedding-3-small")
        "dims": 8,
        "fields": ["text"],
    }
)

ns = ("users", "alice", "memories")
store.put(ns, "mem-diet", {"text": "User is vegetarian and has a peanut allergy.", "category": "personal"})
hits = store.search(ns, query="Recommend a safe dinner meal", limit=2)
print(hits[0].score, hits[0].value["text"])
```

Using `fields=["text"]` prevents noisy metadata keys like timestamps or UUIDs from diluting the embedding vector.

## 9. Step-by-Step Implementation

1. Define your embedding provider (use a real provider in production, or a deterministic offline concept-bucket embedder in tests/tutorials).
2. Pass `index={"embed": ..., "dims": ..., "fields": ["text"]}` when constructing `InMemoryStore` or `PostgresStore`.
3. Seed representative memory documents containing a clear `"text"` field plus clean filterable metadata (`"category"`).
4. Write a recall node that calls `runtime.store.search(ns, query=..., filter=..., limit=k)`.
5. Verify top ranking, hybrid filter enforcement, and non-zero similarity scores with assertions.

## 10. Practical Example

See [`code/01_semantic_memory.py`](./code/01_semantic_memory.py). It uses an 8-dimensional offline `deterministic_embed` built from concept axes so *"Recommend a safe dinner meal"* retrieves *"vegetarian and peanut allergy"*, *"Book my airport airline ticket"* with `category="travel"` retrieves *"window seat on every morning flight"*, and *"LangGraph async testing"* retrieves *"Python typing and pytest checks"*—zero API keys or network calls needed.

## 11. Expected Output

> **Note (Illustrative Output):** `langgraph` is not preinstalled in this audit environment; output below illustrates execution under `langgraph>=1.0.0`.

```text
Food recall: ['User is vegetarian and has a peanut allergy.', 'Prefers a window seat on every morning flight.']
Travel recall: ['Prefers a window seat on every morning flight.']
Top code match score: 0.7071067811865475 -> Writes strict Python typing and runs pytest checks.
Semantic memory assertions passed.
```

## 12. Real-World Applications

- **Personal assistant recall** retrieving relevant habits/constraints only when the current prompt needs them.
- **Enterprise support memory** surfacing similar past resolved tickets (episodic memory) during triage.
- **Preference-aware travel/shopping agents** matching natural queries against saved likes/allergies.
- **Coding assistants** recalling repo-specific style rules relevant to the file being edited.

## 13. Advantages & Limitations

**Advantages**
- Recall scales gracefully to thousands of memories per user without overflowing prompts.
- Hybrid `filter` + `query` narrows search safely inside multi-tenant namespaces.
- Easy to test offline by injecting a deterministic fake embedder.

**Limitations**
- Embedding model changes require re-indexing existing vectors (cannot mix dimensions or incompatible embedding spaces).
- Top-`k` search always returns *something* even when nothing is relevant—always apply a minimum score threshold!
- Embedding every write adds cost/latency; use `index=False` for non-text items and batch inserts when backfilling.

## 14. Common Mistakes & Troubleshooting

- **Dimension mismatch:** `dims` in `IndexConfig` must exactly match `len(embed(["hi"])[0])`.
- **Mixing `fields=["$"]` with volatile IDs:** Embedding raw UUIDs or timestamps degrades recall quality; target `fields=["text"]`.
- **No relevance threshold:** Blindly injecting all `limit=5` memories pollutes prompts with unrelated facts—drop results below your threshold.
- **Zero-vector edge case:** In custom embedders, handle empty/unknown text cleanly (avoid division by zero when L2-normalizing).

## 15. Best Practices

- Store an `"embedding_model"` metadata tag (or plan a backfill script) so upgrades remain traceable.
- Enforce minimum similarity score cutoffs tuned against a labeled evaluation set.
- Keep each memory atomic (one clear fact per entry) rather than embedding huge multi-topic paragraphs.
- Deduplicate or merge near-duplicate memories on write when score exceeds a high threshold (e.g., `> 0.90`).

## 16. Comparison with Related Concepts

| Pattern | Query Mechanism | Best For | Latency / Cost |
| :--- | :--- | :--- | :--- |
| **Exact `store.get()`** | `(namespace, key)` | Singletons (`profile`, `theme`) | Lowest |
| **Filtered `store.search(filter=...)`** | JSON equality/operators | Structured lists (`active=True`) | Low |
| **Semantic `store.search(query=...)`** | Vector similarity | Fuzzy natural-language recall | Embedding cost + vector scan |

## 17. Key Takeaways

- Add `index={"embed": ..., "dims": ..., "fields": [...]}` to turn any LangGraph `Store` into a semantic memory engine.
- Use `fields=["text"]` for crisp embeddings and `index=False` for pure config items.
- Pair `query=` with `filter=` and a minimum `.score` threshold to prevent noisy prompt injection.
- Deterministic fake embedders make semantic memory unit tests fast, reproducible, and free.

## 18. Interview Questions & Answers

1. **Q: Why should you specify `fields=["text"]` instead of relying on the default `["$"]`?**  
   **A:** Default `["$"]` embeds the entire JSON document, including noisy metadata like IDs, categories, or timestamps, which can dilute semantic similarity.

2. **Q: What happens if you change your embedding model from 1536-dim to 1024-dim on an existing `PostgresStore`?**  
   **A:** Stored vectors become incompatible in both dimension and vector space. You must update the schema/index and re-embed existing records in a migration job.

3. **Q: Why does a semantic recall node need a minimum score threshold?**  
   **A:** Because `search(..., limit=k)` returns the *closest* `k` items even if none are truly relevant to the user's question.

4. **Q: How can you test semantic memory in CI without paying API costs or exposing secrets?**  
   **A:** Inject a deterministic offline callable matching `list[str] -> list[list[float]]` into `InMemoryStore(index={"embed": ..., "dims": ...})`.

5. **Q: How do you combine tenant isolation with semantic search?**  
   **A:** Scope the namespace prefix to `(tenant_id, user_id, "memories")` inside `store.search()` and optionally add structured `filter={...}` predicates.

## 19. Official Documentation & References

- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Add Memory Guide](https://docs.langchain.com/oss/python/langgraph/add-memory)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)
