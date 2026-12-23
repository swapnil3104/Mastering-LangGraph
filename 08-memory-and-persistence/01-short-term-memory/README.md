# 01 — Short-Term Memory

> Part of [08 — Memory & Persistence](../README.md).

Learn how LangGraph persists **thread-scoped conversation state** across multiple turns using **Checkpointers** (`InMemorySaver`, `SqliteSaver`, `PostgresSaver`), `MessagesState`, and `thread_id` configuration.

---

## Learning Objectives

- Explain what short-term memory is in LangGraph and how it differs from long-term cross-thread memory.
- Compile a `StateGraph` with `InMemorySaver` and run multi-turn conversations keyed by `thread_id`.
- Verify state isolation across separate threads and inspect saved snapshots with `get_state()`.
- Choose the right checkpointer backend when moving from local prototyping to production.

## Prerequisites

- Completion of [07 — Building AI Agents](../../07-building-ai-agents/README.md).
- Basic familiarity with `StateGraph`, `MessagesState`, and the `add_messages` reducer.
- Python 3.10+ with `langgraph>=1.0.0` and `langchain-core>=1.0.0`.

## Concepts Covered

- Thread-scoped persistence (`config={"configurable": {"thread_id": "..."}}`)
- `MessagesState` and automatic accumulation via `add_messages`
- `InMemorySaver` vs. `SqliteSaver` vs. `PostgresSaver`
- Superstep checkpointing and `get_state()` snapshot inspection
- Thread isolation and context-window growth considerations

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide with Mermaid diagram, APIs, pitfalls, and interview Q&A |
| [`code/01_short_term_memory.py`](./code/01_short_term_memory.py) | Offline runnable example of multi-turn continuity and thread isolation |
| [references.md](./references.md) | Curated official docs and Current vs. Deprecated API notes |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) sections 1–7 for the core mental model and execution flow.
2. Run [`code/01_short_term_memory.py`](./code/01_short_term_memory.py) and inspect how state grows across turns.
4. Review interview questions in [notes.md](./notes.md) and API migrations in [references.md](./references.md).

## Run the Example

```bash
python 08-memory-and-persistence/01-short-term-memory/code/01_short_term_memory.py
```

## Exercises Overview & Expected Outcomes

The exercises guide you from extending `MessagesState` with custom metadata, to swapping in `SqliteSaver` for restart-safe memory, to enforcing a bounded history window. After finishing, you will confidently implement reliable multi-turn agents in LangGraph.

## Official Documentation

- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Memory Guide](https://docs.langchain.com/oss/python/langgraph/add-memory)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)
