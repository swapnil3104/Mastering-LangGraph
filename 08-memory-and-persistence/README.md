# 08 — Memory & Persistence

Master **short-term thread memory** (Checkpointers: `InMemorySaver`, `SqliteSaver`, `PostgresSaver`), **long-term cross-thread memory** (`InMemoryStore`, `PostgresStore`, `Runtime.store`), **namespaces**, **semantic vector search**, **time-travel debugging**, and **conversation history management** in LangGraph (`>=1.0.0`).

> **Scope & Status:** All 8 subtopic lessons, notes, references, exercises, and offline runnable Python examples are complete and aligned with LangGraph `>=1.0.0` APIs.

---

## Module Overview

Stateless graphs forget everything once an `invoke()` call returns. Production agents need two complementary memory layers:

1. **Short-Term Memory (Thread-Scoped Checkpointing):** Saves a serialized `StateSnapshot` at every superstep under a `thread_id`, enabling multi-turn chat continuity, crash recovery, human-in-the-loop pauses, and time-travel replay/forking.
2. **Long-Term Memory (Cross-Thread Store):** Persists application-defined JSON documents (user profiles, facts, preferences, instructions) organized by hierarchical **namespace tuples** and optional **semantic vector indexes**, accessible across *all* threads via `runtime.store`.

Combined with **conversation history controls** (`trim_messages`, `RemoveMessage`, `REMOVE_ALL_MESSAGES`, and summarization), these primitives let you build reliable, context-bounded, auditable agents.

---

## Learning Objectives

By the end of this module, you will be able to:

- Distinguish short-term thread-scoped state (Checkpointer) from long-term cross-thread memory (Store).
- Configure and swap `InMemorySaver`, `SqliteSaver`, and `PostgresSaver` for development vs. production workloads.
- Inspect, rewind, replay, and fork execution histories using `get_state()`, `get_state_history()`, `update_state()`, and `checkpoint_id`.
- Isolate concurrent user sessions with `thread_id`, understand `checkpoint_ns`, and manage thread lifecycles.
- Design hierarchical namespaces and perform CRUD + filtered queries with `InMemoryStore` and `PostgresStore` via `context_schema` and `Runtime[Context]`.
- Enable vector similarity recall on a LangGraph `Store` using `IndexConfig` (`embed`, `dims`, `fields`).
- Bound context-window growth with `trim_messages`, `RemoveMessage`, `REMOVE_ALL_MESSAGES`, and rolling summarization.

---

## Prerequisites

- Completion of [07 — Building AI Agents](../07-building-ai-agents/README.md) (or familiarity with `StateGraph`, `TypedDict`, reducers like `add_messages`, and `compile()`).
- Python 3.10+ with `langgraph>=1.0.0` and `langchain-core>=1.0.0` (plus `langgraph-checkpoint-sqlite` / `langgraph-checkpoint-postgres` for optional SQL backends).
- Basic understanding of JSON serialization, key-value stores, and cosine similarity embeddings.

---

## Dual Memory Architecture

```mermaid
flowchart TB
    U["User Request<br/>config(thread_id) + context(user_id)"] --> G["Compiled StateGraph"]

    subgraph ST["Short-Term Memory (Thread-Scoped)"]
        CP["Checkpointer<br/>InMemorySaver / SqliteSaver / PostgresSaver"]
        SN["StateSnapshots per Superstep<br/>(values, next, metadata, checkpoint_id)"]
        CP --> SN
    end

    subgraph LT["Long-Term Memory (Cross-Thread)"]
        MS["BaseStore<br/>InMemoryStore / PostgresStore"]
        NS["Namespaces + JSON Documents<br/>+ Optional Vector Index"]
        MS --> NS
    end

    G <-->|"load / save at superstep"| CP
    G <-->|"runtime.store get/put/search/delete"| MS
    G --> H["History Control<br/>trim_messages / RemoveMessage / Summary"]
    H --> G
```

---

## Module Contents

| # | Subtopic Folder | Primary Focus | Runnable Example |
| :---: | :--- | :--- | :--- |
| 1 | [01-short-term-memory/](./01-short-term-memory/README.md) | Thread-scoped multi-turn memory with `InMemorySaver` and `MessagesState` | [`01_short_term_memory.py`](./01-short-term-memory/code/01_short_term_memory.py) |
| 2 | [02-long-term-memory/](./02-long-term-memory/README.md) | Cross-thread memory with `InMemoryStore`, `context_schema`, and `Runtime[Context]` | [`01_long_term_memory.py`](./02-long-term-memory/code/01_long_term_memory.py) |
| 3 | [03-checkpointing/](./03-checkpointing/README.md) | Superstep snapshots, `InMemorySaver` vs `SqliteSaver` vs `PostgresSaver`, and pending writes | [`01_checkpointing.py`](./03-checkpointing/code/01_checkpointing.py) |
| 4 | [04-thread-management/](./04-thread-management/README.md) | `thread_id` isolation, `checkpoint_ns`, `get_state`, lifecycle & cleanup | [`01_thread_management.py`](./04-thread-management/code/01_thread_management.py) |
| 5 | [05-state-persistence/](./05-state-persistence/README.md) | `get_state_history`, replay, forking with `update_state(..., as_node=...)`, and durability modes | [`01_state_persistence.py`](./05-state-persistence/code/01_state_persistence.py) |
| 6 | [06-memory-storage/](./06-memory-storage/README.md) | Namespace design, CRUD (`put`/`get`/`search`/`delete`), filtering, and storage backends | [`01_memory_storage.py`](./06-memory-storage/code/01_memory_storage.py) |
| 7 | [07-semantic-memory/](./07-semantic-memory/README.md) | Vector indexing (`IndexConfig`), embeddings, `store.search(..., query=...)`, and hybrid filtering | [`01_semantic_memory.py`](./07-semantic-memory/code/01_semantic_memory.py) |
| 8 | [08-conversation-history/](./08-conversation-history/README.md) | `trim_messages`, `RemoveMessage`, `REMOVE_ALL_MESSAGES`, and rolling summarization | [`01_conversation_history.py`](./08-conversation-history/code/01_conversation_history.py) |

---

## Recommended Learning Sequence

1. Start with **01 — Short-Term Memory** and **02 — Long-Term Memory** to lock in the Checkpointer vs. Store mental model.
2. Deepen your understanding of persistence mechanics in **03 — Checkpointing** and **04 — Thread Management**.
3. Practice debugging, replay, and branching in **05 — State Persistence**.
4. Design scalable cross-thread data models in **06 — Memory Storage** and add recall quality in **07 — Semantic Memory**.
5. Finish with **08 — Conversation History** to keep token budgets and state sizes bounded in production.

---

## Expected Outcomes

After completing all 8 lessons and exercises, you will have:

- Reusable offline patterns for both checkpointer-backed and store-backed LangGraph agents.
- Hands-on fluency with `get_state`, `get_state_history`, `update_state`, `RemoveMessage`, and `trim_messages`.
- Clear backend selection criteria (`InMemorySaver` / `SqliteSaver` / `PostgresSaver` and `InMemoryStore` / `PostgresStore`).
- A production-ready blueprint for combining short-term continuity, long-term semantic recall, and bounded conversation history.

---

## Navigation

- **Previous Module:** [07 — Building AI Agents](../07-building-ai-agents/README.md)
- **Next Module:** [09 — Human in the Loop](../09-human-in-the-loop/README.md)

---

## Official Documentation & References

- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Memory Guide](https://docs.langchain.com/oss/python/langgraph/add-memory)
- [LangGraph Time Travel Guide](https://docs.langchain.com/oss/python/langgraph/use-time-travel)
- [LangGraph Graph API Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
