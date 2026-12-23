# 06 — Memory Storage

> Part of [08 — Memory & Persistence](../README.md).

Design clean, scalable **namespace hierarchies** and master the full **LangGraph Store CRUD & filtering API** (`put`, `get`, `search`, `delete`, `list_namespaces`) across `InMemoryStore` and `PostgresStore`.

---

## Learning Objectives

- Design multi-tenant namespace tuples avoiding key collisions and cross-user leaks.
- Perform exact lookups (`get`), idempotent upserts (`put`), metadata-filtered queries (`search`), namespace discovery (`list_namespaces`), and removals (`delete`).
- Integrate filtered store queries inside a LangGraph node via `Runtime[Context]`.
- Compare `InMemoryStore` vs. `PostgresStore` (and optional custom `BaseStore` implementations) for production workloads.

## Prerequisites

- Completion of [02 — Long-Term Memory](../02-long-term-memory/README.md).
- Basic familiarity with JSON dictionaries, tuple keys, and multi-tenant data modeling.
- Python 3.10+ with `langgraph>=1.0.0`.

## Concepts Covered

- Hierarchical namespace tuples (`(tenant_id, user_id, memory_type)`)
- Complete `BaseStore` CRUD API and `Item` / `SearchItem` metadata
- Structured JSON filtering (`filter={"category": "ops", "active": True}`)
- Prefix listing with `list_namespaces(prefix=...)`
- Backend trade-offs and promotion path (`InMemoryStore` → `PostgresStore`)

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide to store design, CRUD, filtering, Mermaid diagram, and Q&A |
| [`code/01_memory_storage.py`](./code/01_memory_storage.py) | Offline runnable example demonstrating multi-tenant CRUD, filtering, and `list_namespaces` |
| [references.md](./references.md) | Official store docs and Current vs. Deprecated API notes |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) sections 1–7 to master namespace modeling and CRUD semantics.
2. Run [`code/01_memory_storage.py`](./code/01_memory_storage.py) and inspect the filtered query results.
4. Review [references.md](./references.md).

## Run the Example

```bash
python 08-memory-and-persistence/06-memory-storage/code/01_memory_storage.py
```

## Exercises Overview & Expected Outcomes

You will build pagination helpers, implement safe merge-patch updates, and design a soft-delete/archival query layer using metadata filters.

## Official Documentation

- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Add Memory Guide](https://docs.langchain.com/oss/python/langgraph/add-memory)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)
