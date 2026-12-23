# 07 — Semantic Memory

> Part of [08 — Memory & Persistence](../README.md).

Enable **meaning-based recall** in LangGraph using `InMemoryStore` and `PostgresStore` **vector indexing** (`index={"embed": ..., "dims": ..., "fields": ...}`), `store.search(..., query=...)`, and hybrid metadata filtering.

---

## Learning Objectives

- Configure `IndexConfig` (`embed`, `dims`, `fields`) on `InMemoryStore` and `PostgresStore`.
- Explain how LangGraph embeds selected JSON fields on `put()` and ranks candidates by cosine similarity on `search()`.
- Build a deterministic, zero-network offline embedder for reliable tests and CI pipelines.
- Combine semantic similarity (`query=`) with exact metadata predicates (`filter=`) for hybrid recall.

## Prerequisites

- Completion of [06 — Memory Storage](../06-memory-storage/README.md).
- Basic familiarity with vector embeddings and cosine similarity.
- Python 3.10+ with `langgraph>=1.0.0`.

## Concepts Covered

- `IndexConfig` / `index` dict (`embed`, `dims`, `fields`)
- `fields=["text"]` vs. `fields=["$"]` (embedding whole JSON documents)
- `index=False` per-item opt-out on `store.put()`
- `SearchItem.score` and hybrid `query` + `filter` recall
- Deterministic fake embedders for offline testing

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide covering vector indexing, hybrid search, Mermaid diagram, and Q&A |
| [`code/01_semantic_memory.py`](./code/01_semantic_memory.py) | Offline runnable example with deterministic semantic embedder and hybrid filtering |
| [references.md](./references.md) | Official semantic search docs and Current vs. Deprecated API notes |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) sections 1–8 to understand `IndexConfig` and field targeting.
2. Run [`code/01_semantic_memory.py`](./code/01_semantic_memory.py) and inspect ranked matches and `.score`.
4. Review [references.md](./references.md) for production `PostgresStore` + `pgvector` notes.

## Run the Example

```bash
python 08-memory-and-persistence/07-semantic-memory/code/01_semantic_memory.py
```

## Exercises Overview & Expected Outcomes

You will tune `fields` indexing, add a minimum similarity threshold guard to suppress irrelevant memories, and build a memory deduplication check before inserting near-duplicate facts.

## Official Documentation

- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Add Memory Guide](https://docs.langchain.com/oss/python/langgraph/add-memory)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)
