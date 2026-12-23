# Notes — Vector Databases

> Module: **11 — RAG with LangGraph** | Subtopic: **05 — Vector Databases**

## 1. Introduction

An array of 1,000 vectors fits easily in memory and scans in milliseconds. At 10 million chunks across hundreds of tenants with live edits, deletes, and strict access-control rules, naive loops collapse. **Vector databases** combine similarity search indexes, metadata indexes, persistence, replication, and lifecycle operations (`upsert`, `delete`, namespace isolation) so RAG queries stay fast, accurate, and secure.

## 2. What Is the Concept

A vector store persists records of the form `(id, vector, text, metadata)` inside a named **collection** or **namespace** and answers top-$k$ nearest-neighbor queries with optional metadata predicates (e.g., `tenant == "acme" AND doc_type == "policy"`).

## 3. Why It Is Important

- **Low-Latency Scale:** ANN indexes turn $O(N \cdot d)$ full scans into sub-linear approximate lookups at millisecond latency.
- **Security & Multi-Tenancy:** Pre-filtered namespaces and ACL metadata stop cross-tenant data leaks.
- **Idempotency & Freshness:** Deterministic IDs ensure re-running ingestion overwrites records instead of duplicating them; deletes prevent stale "ghost" citations.
- **Operational Reliability:** Persistence, backups, and horizontal scaling keep RAG reliable under production traffic.

## 4. Core Concepts & Terminology

- **Exact Flat Index (Brute Force):** Computes similarity against every vector; 100% recall, ideal under ~50k–100k vectors or for ground-truth benchmarking.
- **HNSW (Hierarchical Navigable Small World):** Graph-based ANN index offering excellent speed/recall trade-offs with higher RAM footprint. Key parameters: `M` (links per node), `ef_construction`, and `ef_search`.
- **IVF (Inverted File Index):** Partitions vectors into Voronoi clusters (`nlist`) and searches only the closest `nprobe` clusters at query time.
- **Product Quantization (PQ):** Compresses vectors into compact sub-vector codes to cut RAM usage at a modest recall cost.
- **Pre-Filtering vs. Post-Filtering:** Pre-filtering applies metadata constraints *before/during* candidate selection (guaranteeing $k$ valid results when available); post-filtering fetches top-$k$ globally and drops unauthorized hits afterward (risking zero results and leaking timing signals).
- **Idempotent Upsert:** Inserting with a stable `chunk_id` updates existing entries rather than creating duplicates.
- **Namespace / Collection:** Logical partition separating environments, tenants, or embedding model versions.

## 5. How It Works Internally

A lifecycle-aware vector workflow inside LangGraph separates write and read paths:

1. **Write Path (`upsert`):** Validates vector dimension and non-empty ID, computes/stores records inside the target `namespace`, and updates existing IDs in place.
2. **Prune Path (`delete`):** Removes retired `chunk_id`s or all chunks sharing a deleted `parent_doc_id` / `source`.
3. **Read Path (`query`):** Checks `namespace` existence, applies metadata **pre-filter** predicates, computes similarity scores on eligible candidates, applies `min_score`, and returns top-$k$ hits.

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    S((START)) --> OP{"operation?"}
    OP -- "upsert" --> UP["upsert_records (idempotent by id)"]
    OP -- "delete" --> DL["delete_records"]
    OP -- "query" --> PF["pre_filter (namespace + metadata)"]
    PF --> NN["rank_top_k (cosine / ANN)"]
    UP --> E((END))
    DL --> E
    NN --> E
```

## 7. Important APIs, Classes, Methods & Parameters

| API / Symbol | Package | Purpose & Key Parameters |
| :--- | :--- | :--- |
| `VectorStore` | `langchain_core.vectorstores` | Abstract interface exposing `add_documents`, `delete`, `similarity_search`, and `as_retriever`. |
| `InMemoryVectorStore` | `langchain_core.vectorstores` | Built-in lightweight store for prototyping and unit tests. |
| `similarity_search_with_score(q, k, filter)` | `VectorStore` | Returns `(Document, score)` tuples honoring metadata filter predicates. |
| `as_retriever(search_type, search_kwargs)` | `VectorStore` | Wraps a store as a runnable retriever (`k`, `filter`, `score_threshold`). |
| `StateGraph` / `START` / `END` | `langgraph.graph` | Coordinates conditional `upsert`, `delete`, and `query` routes. |

## 8. Syntax & Code Explanations

```python
def matches_filter(metadata: dict[str, object], filters: dict[str, object]) -> bool:
    return all(metadata.get(key) == val for key, val in filters.items())
```

- **Why apply `matches_filter` *before* sorting and slicing `[:top_k]`?** If 90% of documents belong to `tenant="alpha"` and you query `tenant="beta"` with `top_k=3`, post-filtering top-3 global hits can return **0** valid results even when `"beta"` owns 50 relevant chunks.
- **Why validate dimensions on upsert?** Catching a 384-dim vs. 1536-dim mismatch on write prevents corrupting the entire collection.

## 9. Step-by-Step Implementation

1. Build `InMemoryVectorDB` storing records keyed by `namespace -> doc_id -> VectorRecord`.
2. Add `upsert(namespace, records)` validating consistent vector dimensions and updating existing IDs in place.
3. Add `delete(namespace, doc_ids)` returning removed counts cleanly.
4. Add `query(namespace, query_vec, top_k, filters, min_score)` performing pre-filtered cosine ranking.
5. Wrap `upsert`, `delete`, and `query` inside a LangGraph `StateGraph` routed by `state["operation"]`.
6. Assert idempotency (double upsert keeps count constant), deletion removal, namespace isolation, and pre-filter accuracy.

## 10. Practical Examples

See [code/01_vector_databases.py](./code/01_vector_databases.py). It uses zero external vector-DB packages and demonstrates every production invariant: idempotent upserts, dimension validation, deletions, multi-tenant namespaces, and exact pre-filtering before top-$k$ slicing.

Production options implementing LangChain's `VectorStore` interface include pgvector (PostgreSQL), Qdrant, Weaviate, Milvus, Pinecone, OpenSearch, and Chroma.

## 11. Expected Output

*Illustrative output (the audit environment validates syntax with `py_compile`; `langgraph` is not preinstalled here):*

```text
After upsert (twice): acme count=3, beta count=1
Filtered query (acme, category=security): [('sec-1', 0.491)]
Namespace query (beta): [('beta-1', 0.388)]
After delete ['ops-1']: acme count=2

All assertions passed!
```

## 12. Real-World Applications

- **Multi-Tenant SaaS Copilots:** Enforcing strict tenant isolation using namespaces plus ACL metadata pre-filters.
- **PostgreSQL + pgvector Stacks:** Keeping transactional data, RBAC tables, and embeddings in one ACID database.
- **High-Throughput E-Commerce / Media Search:** Scaling millions of product/text vectors via HNSW + quantization.
- **Compliance Audits:** Hard-deleting revoked or expired policy chunks immediately across all namespaces.

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Fast approximate search at million/billion scale | ANN trades a small amount of recall for speed |
| Native metadata filtering and multi-tenancy | High-cardinality filters on HNSW require tuned pre-filtering |
| Idempotent updates and real-time deletes | RAM cost for HNSW can grow large without quantization |
| Clean abstraction via `VectorStore` | Overkill for tiny static corpora (<5k chunks) where flat scan suffices |

## 14. Common Mistakes & Troubleshooting

- **Post-Filtering for Tenant Security:** Drops valid results on selective filters and wastes top-$k$ budget on unauthorized records. Always pre-filter.
- **Random UUIDs on Re-Ingestion:** Running an ingestion job twice duplicates every chunk instead of updating in place. Use deterministic hashes (`doc_id:chunk_index`).
- **Forgetting Deletes on Document Updates:** When a 10-chunk doc shrinks to 6 chunks, chunks 6–9 linger as stale ghosts unless you delete by `parent_doc_id` before upserting.
- **Ignoring Score Direction:** Some stores return cosine *distance* (`0` = identical), while others return *similarity* (`1` = identical). Always verify metric sign before applying thresholds!
- **Skipping Recall Benchmarks for ANN:** Default `ef_search` values may quietly drop recall after corpus growth; measure ANN vs. exact flat recall periodically.

## 15. Best Practices

- Choose the simplest store that fits your scale (PostgreSQL/pgvector is often ideal if you already run Postgres).
- Enforce deterministic IDs and parent-document deletion sweeps during re-indexing.
- Name collections with the embedding model version (`kb_openai_v3_1536`) to simplify migrations.
- Always enforce tenant/ACL filters inside server-side code—never trust an LLM to pass its own `tenant_id`.

## 16. Comparison with Related Concepts

| Index Type | Recall | Query Latency | RAM Usage | Best For |
| :--- | :--- | :--- | :--- | :--- |
| **Flat (Exact)** | 100% | Slow on large $N$ | Low | Small corpora (<50k), evaluation ground truth |
| **HNSW** | Very High (95–99%) | Very Fast | High | Low-latency production RAG with live inserts |
| **IVF / IVF-PQ** | Tunable | Fast | Low–Medium | Very large read-heavy corpora under RAM limits |
| **Inverted Index (BM25)** | Exact lexical | Very Fast | Low | Exact IDs, keywords, rare codes (pair with vectors) |

## 17. Key Takeaways

- Vector databases pair similarity indexes (exact or ANN) with metadata filtering, namespaces, and lifecycle operations.
- Use **pre-filtering** for ACLs/tenancy, **deterministic IDs** for idempotent upserts, and **source-scoped deletes** to eliminate stale chunks.
- Remember to check whether your store returns **distance** (lower is better) or **similarity** (higher is better).

## 18. Interview Questions & Answers

1. **Q: Why is post-filtering dangerous in multi-tenant RAG systems?**
   - **A:** Post-filtering retrieves global top-$k$ vectors first and discards unauthorized rows afterward. For a small tenant, all top-$k$ global matches might belong to other tenants, yielding zero results despite relevant authorized documents existing. Always enforce ACL/tenant constraints via pre-filtering or separate namespaces.

2. **Q: How does HNSW achieve fast nearest-neighbor search?**
   - **A:** HNSW builds a multi-layer proximity graph where upper layers hold sparse long-range links and lower layers hold dense local neighborhoods. Queries greedily descend from the top layer to quickly zoom into the target region, then run a bounded beam search (`ef_search`) at layer 0.

3. **Q: When would you pick exact flat search over HNSW?**
   - **A:** When the corpus is small (e.g., under ~50k vectors), when 100% recall is mandatory, during unit testing/evaluation baselines, or when selective metadata filters already reduce the candidate set to a few thousand rows.

4. **Q: How do you prevent stale "ghost" chunks when a document shrinks during an update?**
   - **A:** Tag every chunk with `parent_doc_id` (and optionally `ingestion_run_id`). On update, delete all existing chunks matching that `parent_doc_id` (or delete any chunk whose ID is not in the new set) alongside upserting the fresh chunks.

5. **Q: What is the trade-off controlled by `ef_search` in HNSW?**
   - **A:** Higher `ef_search` explores more graph neighbors during query time, improving recall at the cost of higher query latency and CPU usage. Lower `ef_search` is faster but risks missing true nearest neighbors.

## 19. Official Documentation & References

- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag)
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
