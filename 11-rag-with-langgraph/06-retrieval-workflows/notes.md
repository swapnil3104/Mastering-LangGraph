# Notes — Retrieval Workflows

> Module: **11 — RAG with LangGraph** | Subtopic: **06 — Retrieval Workflows**

## 1. Introduction

Most RAG quality ceilings are **retrieval problems**, not generation problems. Even a frontier LLM cannot produce the right answer if the right passage never enters the top-$k$ context window. Production **retrieval workflows** layer complementary stages—query rewriting/expansion, parallel sparse + dense retrieval, rank fusion, diversity filtering, and cross-encoder reranking—inside a stateful **LangGraph** graph.

## 2. What Is the Concept

A **retrieval workflow** treats retrieval as a multi-step pipeline rather than a single `vectorstore.similarity_search()` call:

1. **Query Preparation:** Normalize, rewrite, or expand the query into complementary phrasings.
2. **Candidate Generation (High Recall):** Run **sparse BM25** (exact keywords, codes, names) and **dense vectors** (paraphrases, semantics) in parallel.
3. **Rank Fusion:** Merge heterogeneous result lists fairly using **Reciprocal Rank Fusion (RRF)**.
4. **Reranking & Diversity (High Precision):** Re-score fused candidates with a finer-grained model (or overlap/exact-match scorer) and reduce redundancy via **MMR**.

## 3. Why It Is Important

- **Solves Vocabulary Mismatch AND Exact-Match Blind Spots:** Dense catches synonyms; BM25 catches SKUs, error codes (`ERR-429`), and API flags.
- **Avoids Score-Scale Bugs:** BM25 scores can range from `0` to `25+` while cosine similarity lives in `[-1, 1]`. RRF merges *ranks*, avoiding fragile manual normalization.
- **Reduces Duplicate Context:** MMR prevents 4 nearly identical chunks from crowding out a crucial complementary passage.
- **Controls Token Budget:** Narrowing 20 high-recall candidates down to the best 3–5 reranked chunks sharpens accuracy and cuts LLM cost.

## 4. Core Concepts & Terminology

- **BM25 (Best Matching 25):** Probabilistic lexical ranking function combining inverse document frequency (IDF), saturating term frequency ($k_1$), and document length normalization ($b$).
- **Hybrid Search:** Combining sparse (lexical) and dense (semantic) retrieval signals.
- **Reciprocal Rank Fusion (RRF):** Sums $\frac{1}{k + \text{rank}_i(d)}$ across ranked lists (typically $k = 60$), rewarding documents ranked highly by *multiple* retrievers.
- **Multi-Query Expansion:** Generating alternative query variants to broaden recall across phrasings.
- **Cross-Encoder Reranker:** Scores `(query, passage)` pairs jointly with full attention—slower than bi-encoders, so applied only to top-$N$ candidates (e.g., $N = 20\text{–}50$).
- **MMR (Maximal Marginal Relevance):** Iteratively selects documents maximizing $\lambda \cdot \text{sim}(q, d) - (1 - \lambda) \cdot \max_{s \in S} \text{sim}(d, s)$ to balance relevance and novelty.

## 5. How It Works Internally

LangGraph can run `bm25_retrieve` and `dense_retrieve` in parallel supersteps fanning into `rrf_fuse`:

1. **`bm25_retrieve`:** Scores documents with BM25 and emits `bm25_hits` (ordered list of `(doc_id, score)`).
2. **`dense_retrieve`:** Computes cosine similarity on dense vectors and emits `dense_hits`.
3. **`rrf_fuse`:** Combines both rankings via RRF ($k=60$ or smaller $k$ for short corpora), keeping the union of candidates sorted by fused score.
4. **`rerank_mmr`:** Applies a simulated cross-encoder relevance boost (exact phrase + token coverage + RRF prior) followed by greedy MMR selection so duplicate passages get penalized.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S((START)) --> QP["prepare_query"]
    QP --> BM["bm25_retrieve (lexical)"]
    QP --> DN["dense_retrieve (semantic)"]
    BM --> RF["rrf_fuse"]
    DN --> RF
    RF --> RK["rerank_and_mmr"]
    RK --> E((END))
```

## 7. Important APIs, Classes, Methods & Parameters

| API / Symbol | Package | Purpose & Key Parameters |
| :--- | :--- | :--- |
| `StateGraph` fan-out / fan-in | `langgraph.graph` | Multiple edges leaving `prepare_query` run in parallel; `rrf_fuse` waits for both branches to complete. |
| `BaseRetriever` | `langchain_core.retrievers` | Standard interface (`invoke(query) -> list[Document]`). |
| `k` (RRF constant) | Algorithm param | Smoothing constant (default `60`) preventing rank-1 outliers from dominating unfairly. |
| `k1`, `b` (BM25 params) | Algorithm param | `k1` (`1.2–2.0`) controls TF saturation; `b` (`0.75`) controls length normalization. |
| `lambda_mult` (MMR) | Algorithm param | Trade-off in `[0, 1]`: `1.0` = pure relevance, `0.5` = balanced relevance & diversity. |

## 8. Syntax & Code Explanations

```python
def reciprocal_rank_fusion(
    ranked_lists: list[list[str]],
    k: int = 60,
) -> list[tuple[str, float]]:
    scores: dict[str, float] = {}
    for ranked_ids in ranked_lists:
        for rank, doc_id in enumerate(ranked_ids, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda pair: pair[1], reverse=True)
```

- **Why `start=1`?** Rank-1 items receive `1 / (k + 1)` rather than `1 / k`, matching the original Cormack et al. (2009) RRF definition.
- **Why parallel branches need distinct state keys?** `bm25_retrieve` writes `bm25_hits` while `dense_retrieve` writes `dense_hits`; writing separate keys avoids concurrent write conflicts without needing custom reducers.

## 9. Step-by-Step Implementation

1. Implement a compact pure-Python `BM25Index` supporting `k1=1.5`, `b=0.75`, and exact identifier tokenization (preserving codes like `err-429`).
2. Implement a `DenseIndex` using deterministic L2-normalized word + character-trigram vectors.
3. Build `RetrievalState` with separate keys for `bm25_hits`, `dense_hits`, `fused_hits`, and `final_hits`.
4. Wire fan-out from `prepare_query` to both `bm25_retrieve` and `dense_retrieve`, then fan-in to `rrf_fuse` -> `rerank_mmr`.
5. Run queries where exact codes favor BM25, paraphrases favor dense, and duplicate passages test MMR deduplication.

## 10. Practical Examples

See [code/01_retrieval_workflows.py](./code/01_retrieval_workflows.py). It demonstrates true LangGraph fan-out/fan-in parallel retrieval (`bm25_retrieve` + `dense_retrieve`), RRF fusion, and greedy MMR diversity reranking—all offline with zero external dependencies beyond `langgraph`.

In production, swap in native hybrid endpoints (Qdrant, Weaviate, Elasticsearch/OpenSearch, Postgres `tsvector + pgvector`) and a real cross-encoder reranker (Cohere Rerank, BGE-Reranker, or FlashRank).

## 11. Expected Output

*Illustrative output (the audit environment validates syntax with `py_compile`; `langgraph` is not preinstalled here):*

```text
Query: "ERR-429 rate limit retry backoff policy"
BM25 hits:   [('err-429-doc', 3.42), ('err-429-dup', 3.18), ('retry-guide', 1.15)]
Dense hits:  [('retry-guide', 0.41), ('err-429-doc', 0.39), ('err-429-dup', 0.37)]
RRF fused:   [('err-429-doc', 0.0325), ('retry-guide', 0.0320), ('err-429-dup', 0.0318)]
MMR final:   ['err-429-doc', 'retry-guide'] (duplicate 'err-429-dup' suppressed!)

All assertions passed!
```

## 12. Real-World Applications

- **Developer & SRE Search:** Matching exact exception codes (`OOMKilled`, `ERR-429`) alongside natural-language symptoms.
- **Enterprise Support Hubs:** Ensuring multiple product guides don't collapse into near-duplicate copies of one FAQ page.
- **Legal & Medical Discovery:** Maximizing recall via multi-query + hybrid search before strict cross-encoder reranking.
- **E-Commerce Search:** Blending brand/SKU exact matches with semantic style similarity.

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Consistently beats pure dense or pure BM25 on real queries | Higher pipeline complexity (two indexes + fusion + reranker) |
| RRF works cleanly without calibrating raw score scales | Cross-encoder rerankers add ~50–250 ms latency per query |
| MMR boosts evidence diversity within tight context budgets | Needs careful tuning of `k`, weights, and `lambda_mult` |
| Native parallel fan-out in LangGraph hides retriever latency | Duplicate handling can drop subtle variant clauses if `lambda` is too low |

## 14. Common Mistakes & Troubleshooting

- **Adding Raw BM25 + Cosine Scores:** One BM25 outlier (`18.4`) completely overwhelms cosine (`0.82`). Use RRF or min-max/z-score normalization instead.
- **Stripping Punctuation That Breaks Error Codes:** Splitting `ERR-429` carelessly or removing digits destroys exact-match recall.
- **Running a Cross-Encoder Over the Whole Corpus:** Bi-encoders scale to millions; cross-encoders must only re-score a small candidate pool (e.g., top 20–50).
- **Concurrent State Key Overwrites:** If two parallel LangGraph nodes write the exact same unannotated key, LangGraph raises an `InvalidUpdateError`. Use distinct keys or reducers.

## 15. Best Practices

- Treat **Hybrid (BM25 + Dense) + RRF** as your default production baseline once a naive vector retriever hits a recall plateau.
- Keep candidate recall wide (`k=20` per branch), fuse, then trim tightly (`top_k=3–5`) with a reranker.
- Apply **MMR** when corpora contain mirrored pages, versioned snapshots, or repetitive FAQs.
- Measure **Recall@20** (retrieval ceiling) separately from **Precision@5 / MRR** (reranker effectiveness).

## 16. Comparison with Related Concepts

| Stage | Primary Goal | Typical Input -> Output | Speed |
| :--- | :--- | :--- | :--- |
| **BM25 (Sparse)** | Exact keyword/code recall | Corpus -> Top 20 | Very Fast |
| **Dense Retrieval** | Semantic/paraphrase recall | Corpus -> Top 20 | Fast (ANN) |
| **RRF Fusion** | Scale-free list merging | $M$ lists -> Top 20–40 | Instant |
| **Cross-Encoder Rerank** | Fine-grained pair relevance | Top 20–40 -> Top 5 | Moderate |
| **MMR Selection** | Diverse, non-redundant context | Top 20 -> Top 3–5 | Instant |

## 17. Key Takeaways

- Hybrid retrieval combines **exact lexical BM25** with **semantic dense search** to cover both error codes and paraphrases.
- **Reciprocal Rank Fusion (RRF)** safely merges lists without brittle score-scale calibration.
- **MMR and reranking** turn broad candidate pools into crisp, diverse context windows ready for grounded generation.

## 18. Interview Questions & Answers

1. **Q: Why is RRF preferred over naively summing BM25 and cosine scores?**
   - **A:** BM25 scores are unbounded positive floats whose scale depends on corpus size and query length, whereas cosine similarities lie in `[-1, 1]`. Summing them directly lets whichever retriever has larger magnitude dominate. RRF operates purely on ordinal ranks, making it robust and calibration-free.

2. **Q: What does the constant `k` (commonly 60) do in Reciprocal Rank Fusion?**
   - **A:** `k` dampens the advantage of being rank 1 over rank 2 or 3. A smaller `k` heavily rewards #1 hits from a single retriever; a larger `k` (like 60) favors consensus documents appearing high across *multiple* retrievers.

3. **Q: Why can't you just use a cross-encoder instead of a bi-encoder vector database?**
   - **A:** Bi-encoders precompute document vectors offline so query-time search is a fast dot product/ANN lookup. Cross-encoders concatenate `(query, doc)` and run full transformer attention per pair, making them accurate but orders of magnitude too slow to scan millions of documents. Use bi-encoders + BM25 for retrieval, then cross-encoders for top-$N$ reranking.

4. **Q: What problem does Maximal Marginal Relevance (MMR) solve?**
   - **A:** When a corpus contains repeated boilerplate or near-duplicate docs, pure relevance sorting returns 5 copies of the same answer. MMR penalizes candidates overly similar to already-selected passages, freeing context slots for complementary facts.

5. **Q: How do you execute BM25 and dense search concurrently in LangGraph?**
   - **A:** Add edges from the upstream query node to both `bm25_retrieve` and `dense_retrieve`, have each write to its own state key (`bm25_hits`, `dense_hits`), and connect both nodes into the downstream `rrf_fuse` node. LangGraph runs the parallel branches in the same superstep and waits before invoking `rrf_fuse`.

## 19. Official Documentation & References

- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag)
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
