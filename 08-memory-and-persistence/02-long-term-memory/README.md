# 02 — Long-Term Memory

> Part of [08 — Memory & Persistence](../README.md).

Learn how to give LangGraph agents **cross-thread memory** using `BaseStore` (`InMemoryStore`, `PostgresStore`), hierarchical **namespaces**, `context_schema`, and `Runtime[Context]`.

---

## Learning Objectives

- Distinguish short-term thread state (Checkpointer) from long-term cross-thread memory (`Store`).
- Wire both a checkpointer and a store into `builder.compile(checkpointer=..., store=...)`.
- Pass typed static identifiers (`user_id`, `tenant_id`) with `context_schema` and `Runtime[Context]` (`langgraph>=1.0.0`).
- Read and write persistent user facts across brand-new `thread_id` sessions while enforcing per-user namespace isolation.

## Prerequisites

- Completion of [01 — Short-Term Memory](../01-short-term-memory/README.md).
- Familiarity with Python `@dataclass` and type annotations.
- Python 3.10+ with `langgraph>=1.0.0` and `langchain-core>=1.0.0`.

## Concepts Covered

- LangGraph `BaseStore` abstraction (`InMemoryStore`, `PostgresStore`)
- Namespace tuples (e.g., `("users", user_id, "preferences")`)
- `context_schema` and `runtime: Runtime[Context]` injection
- Cross-thread read/write memory lifecycle (`put`, `get`, `search`, `delete`)
- Combining semantic, episodic, and procedural long-term memory types

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide covering dual memory, `Runtime.store`, namespaces, and interview Q&A |
| [`code/01_long_term_memory.py`](./code/01_long_term_memory.py) | Offline runnable example proving cross-thread persistence and user isolation |
| [references.md](./references.md) | Curated official docs and Current vs. Deprecated API notes |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) to internalize the checkpointer-vs-store boundary and `Runtime[Context]`.
2. Run [`code/01_long_term_memory.py`](./code/01_long_term_memory.py) and trace how `alice-thread-2` recalls facts written in `alice-thread-1`.
4. Review [references.md](./references.md) for current `langgraph>=1.0.0` APIs.

## Run the Example

```bash
python 08-memory-and-persistence/02-long-term-memory/code/01_long_term_memory.py
```

## Exercises Overview & Expected Outcomes

You will extend the agent to store multiple structured preference keys, separate episodic vs. semantic memory namespaces, and simulate a background memory-writer node.

## Official Documentation

- [LangGraph Add Memory Guide](https://docs.langchain.com/oss/python/langgraph/add-memory)
- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)
