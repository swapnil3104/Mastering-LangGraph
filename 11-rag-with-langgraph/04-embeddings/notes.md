# Notes — Embeddings

> Module: **11 — RAG with LangGraph** | Subtopic: **04 — Embeddings**

## 1. Introduction

Keyword search fails when a user asks *"how do I roll back a failed release?"* and the runbook says *"reverting a broken deployment"*. **Embeddings** solve that vocabulary mismatch by mapping words, sentences, and chunks into dense numeric vectors so related concepts land close together in geometric space.

## 2. What Is the Concept

An **embedding model** is a function $f(\text{text}) \rightarrow \mathbb{R}^d$ mapping text into a fixed-dimensional vector of floats. Two texts with similar meaning produce vectors with small angular distance (high cosine similarity). In production RAG, **dense embeddings** (from neural encoders) are often paired with **sparse embeddings** (TF-IDF/BM25) for exact keyword precision.

## 3. Why It Is Important

- **Semantic Matching:** Captures paraphrases, synonyms, and conceptual similarity beyond exact keywords.
- **Fast Top-$k$ Search:** Numerical vectors support vectorized matrix ops and Approximate Nearest Neighbor (ANN) indexes at million-document scale.
- **Cost Efficiency via Caching:** Embedding calls cost time and money; caching by `(model_id, text_hash)` prevents paying twice for unchanged chunks.
- **Dimensionality Discipline:** Understanding norms and vector dimensions avoids subtle ranking bugs across databases.

## 4. Core Concepts & Terminology

- **Dense Vector:** Fixed-length array (e.g., 384–3072 floats) where almost every coordinate is nonzero; produced by neural encoders.
- **Sparse Vector:** Very high-dimensional vector where only terms present in the text are nonzero (BM25, TF-IDF, SPLADE).
- **L2 Normalization:** Scaling vector $v$ by $\|v\|_2$ so its length equals `1.0`.
- **Cosine Similarity:** $\frac{u \cdot v}{\|u\|_2 \|v\|_2}$ — measures angle between vectors in $[-1, 1]$.
- **Dot Product (Inner Product):** $u \cdot v$ — equals cosine similarity when both vectors are L2-normalized.
- **Euclidean (L2) Distance:** $\|u - v\|_2$ — lower values mean closer; monotonically inverted relative to cosine for unit vectors ($\|u - v\|_2^2 = 2 - 2\cos\theta$).
- **Matryoshka Embeddings:** Models trained so leading vector prefixes (e.g., first 256 of 1536 dims) retain strong accuracy after re-normalization.
- **Embedding Drift / Space Mismatch:** Vectors from two different models (or versions) are mathematically incomparable even if they share the same dimension $d$.

## 5. How It Works Internally

A production-grade embedding node inside LangGraph performs these steps:

1. **Normalize & Hash:** Canonicalizes text and computes a cache key incorporating `model_id` and `sha256(text)`.
2. **Cache Lookup (`check_cache`):** Splits inputs into `cache_hits` (already embedded) and `cache_misses` (requiring computation).
3. **Batched Embedding (`embed_misses`):** Calls the embedding backend in fixed-size batches (never one-by-one HTTP requests) and L2-normalizes output vectors.
4. **Update Cache & Score (`rank_similarities`):** Stores newly generated vectors and compares the query vector against document vectors using cosine, dot, or L2 distance.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S((START)) --> CK["check_cache (model_id + text_hash)"]
    CK --> BR{"Cache Misses?"}
    BR -- "Yes" --> EM["embed_batches + L2_normalize"]
    BR -- "No" --> MG["assemble_vectors"]
    EM --> MG
    MG --> RK["score_similarity (cosine / dot / L2)"]
    RK --> E((END))
```

## 7. Important APIs, Classes, Methods & Parameters

| API / Symbol | Package | Purpose & Key Parameters |
| :--- | :--- | :--- |
| `Embeddings` | `langchain_core.embeddings` | Abstract interface exposing `embed_documents(texts)` and `embed_query(text)`. |
| `embed_documents(list[str])` | `Embeddings` | Batch-embeds corpus chunks (some asymmetric models use a passage prompt/prefix). |
| `embed_query(str)` | `Embeddings` | Embeds a single user query (asymmetric models may apply a query instruction prefix). |
| `StateGraph` / `add_conditional_edges` | `langgraph.graph` | Orchestrates cache lookup, conditional batch embedding, and similarity scoring. |
| `math.sqrt` / `hashlib.blake2b` | Python stdlib | Supports offline hashed projection vectors and exact L2 normalization. |

## 8. Syntax & Code Explanations

```python
import math


def l2_normalize(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vec))
    return [0.0 for _ in vec] if norm == 0.0 else [x / norm for x in vec]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return 0.0 if na == 0.0 or nb == 0.0 else dot / (na * nb)
```

- **Why check `norm == 0.0`?** Empty or out-of-vocabulary inputs produce zero vectors; dividing blindly raises `ZeroDivisionError`.
- **Why distinguish `embed_query` from `embed_documents`?** Asymmetric retrieval encoders (like E5 or BGE) expect different prefixes for queries vs. passages to align short questions with longer paragraphs.

## 9. Step-by-Step Implementation

1. Implement a deterministic offline feature-hashing embedder (using unigrams + character n-grams projected into a fixed dimension $d=64$ and L2-normalized) so it runs offline without ML weights.
2. Add a cache keyed by `f"{model_id}:{sha256(text)[:16]}"`.
3. Define `EmbeddingState` carrying `model_id`, `documents`, `query`, `cache`, `cache_hits`, `cache_misses`, `doc_vectors`, `query_vector`, and `rankings`.
4. Wire `check_cache` -> conditional `embed_misses` -> `assemble_and_rank` in a `StateGraph`.
5. Run twice against the same cache dictionary: assert the first run computes misses and populates the cache, and the second run achieves 100% cache hits with identical similarity scores.

## 10. Practical Examples

See [code/01_embeddings.py](./code/01_embeddings.py). It computes deterministic 64-dim L2-normalized vectors using hashed word + character trigram features, validates that cosine similarity equals dot product on unit vectors, verifies the identity `L2^2 == 2 - 2*cosine`, and proves caching eliminates redundant embedding calls on repeated runs.

In production, swap `DeterministicHashEmbedder` with any `langchain_core.embeddings.Embeddings` implementation (OpenAI, Cohere, Vertex AI, Hugging Face, or local ONNX models).

## 11. Expected Output

*Illustrative output (the audit environment validates syntax with `py_compile`; `langgraph` is not preinstalled here):*

```text
Run 1: hits=0, misses=4
  1. chunk-rollback | cosine=0.5210 | dot=0.5210 | l2_dist=0.9788
  2. chunk-deploy   | cosine=0.3125 | dot=0.3125 | l2_dist=1.1726
Run 2: hits=4, misses=0 (100% cache hit)

All assertions passed!
```

## 12. Real-World Applications

- **Semantic FAQ Matching:** Mapping informal user questions to canonical support articles.
- **Duplicate / Near-Duplicate Clustering:** Grouping similar bug reports or customer tickets by cosine threshold.
- **Cross-Lingual Search:** Using multilingual encoders to query English documentation in another language.
- **Hybrid Retrieval:** Combining dense semantic vectors with sparse BM25 scores for exact codes, SKUs, and error messages.

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Matches paraphrases and conceptual intent | Weak on exact IDs, SKUs, acronyms, and rare error codes |
| Fixed vector size enables fast ANN indexing | Requires full re-indexing whenever switching embedding models |
| Content-hash caching eliminates repeat compute | Long chunks get diluted (must respect token limits) |
| Unit normalization simplifies similarity math | Cosine scores are not universal probabilities across different models |

## 14. Common Mistakes & Troubleshooting

- **Mixing Embedding Models Between Index and Query:** Produces meaningless random rankings—always store `model_id` and `dimension` in index metadata and fail fast on mismatch.
- **Forgetting to Re-Normalize After Truncating Vectors:** Breaks dot-product equivalence and skews rankings.
- **Embedding Uncleaned Boilerplate:** Headers/footers and repeated disclaimers drag every document toward the same centroid (**anisotropy**).
- **Skipping Batching:** Sending 10,000 sequential API calls hits rate limits and slows indexing by 20–50×.
- **Hardcoding Similarity Thresholds Across Models:** A `0.75` cosine threshold in one model may correspond to `0.35` in another; always calibrate on your eval set.

## 15. Best Practices

- Key caches by `(model_id, embedding_dim, normalized_text_hash)`.
- L2-normalize vectors on write if your vector DB uses inner-product or cosine metrics.
- Store `embedding_model` alongside each vector collection and support blue/green index rebuilds for model upgrades.
- Pair dense embeddings with lexical BM25 search ([06 — Retrieval Workflows](../06-retrieval-workflows/README.md)) whenever users search for exact identifiers or jargon.

## 16. Comparison with Related Concepts

| Representation | Captures Meaning? | Exact Keyword/ID Recall? | Storage Footprint |
| :--- | :--- | :--- | :--- |
| **Dense Embeddings** | High | Low–Medium | Fixed (`d * 4` bytes float32; compressible with quantization) |
| **Sparse (BM25 / TF-IDF)** | Low | Very High | Variable (inverted index posting lists) |
| **Learned Sparse (SPLADE)** | Medium–High | High | Medium |
| **Hybrid (Dense + Sparse)** | Very High | Very High | Combined (best production default) |

## 17. Key Takeaways

- Embeddings encode semantic meaning geometrically; **L2 normalization** aligns cosine, dot product, and Euclidean distance.
- Never mix vectors produced by different embedding models or versions.
- Content-hash caching with `model_id` scoping cuts latency and cost dramatically during iterative ingestion.

## 18. Interview Questions & Answers

1. **Q: When are cosine similarity and dot product mathematically identical?**
   - **A:** When both vectors are L2-normalized (`||u|| == ||v|| == 1`). On the unit hypersphere, `dot(u, v)` equals `cos(theta)`, and Euclidean distance squared equals `2 - 2 * cos(theta)`, so all three induce the exact same ranking.

2. **Q: Why can you never compare vectors from `model-A` and `model-B` even if both output 768 floats?**
   - **A:** Each model learns an arbitrary coordinate system (latent rotation/basis). Coordinate `i` in `model-A` has no relation to coordinate `i` in `model-B`. Comparing them is equivalent to comparing GPS latitude to temperature.

3. **Q: What is the difference between symmetric and asymmetric embedding models?**
   - **A:** Symmetric models embed comparable texts (e.g., clustering similar tickets). Asymmetric models are trained to match short queries to longer passages and typically require distinct prompt prefixes or separate `embed_query` vs. `embed_documents` calls.

4. **Q: Why do pure dense embeddings sometimes miss exact part numbers or function names?**
   - **A:** Subword tokenization splits rare codes into arbitrary fragments whose semantic meaning wasn't well represented during contrastive training. Sparse lexical search (BM25) handles exact rare tokens far better, which is why hybrid search is preferred.

5. **Q: How do you safely upgrade an embedding model in production without downtime?**
   - **A:** Perform a blue/green index migration: build a new versioned collection (`docs_v2`) using the new model while serving live traffic from `docs_v1`, evaluate quality on a benchmark set, flip the read alias atomically, and keep `docs_v1` briefly for instant rollback.

## 19. Official Documentation & References

- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag)
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
