# 05 — MessagesState

Manage chat conversation histories cleanly with the built-in `MessagesState` schema and the `add_messages` reducer—supporting message coercion, ID-based upserts, and safe pruning with `RemoveMessage`.

## Topic Overview

Almost every conversational agent stores a list of LLM messages (`HumanMessage`, `AIMessage`, `SystemMessage`, `ToolMessage`). Plain `operator.add` breaks down quickly when you need to revise a message, avoid duplicates on retry, or trim old turns to stay within context limits. `MessagesState` and `add_messages` solve all three problems out of the box.

## Learning Objectives

By the end of this lesson, you will be able to:

- Subclass `MessagesState` to combine ID-aware chat history with custom domain fields.
- Explain how `add_messages` handles message coercion, UUID assignment, ID-based replacement (upsert), and `RemoveMessage` deletion.
- Safely prune conversation histories (including `REMOVE_ALL_MESSAGES`) without corrupting tool-call sequences.
- Persist multi-turn conversations using `InMemorySaver` and `thread_id`.

## Prerequisites

- [04 — Reducers](../04-reducers/README.md) (`Annotated` and `BinaryOperatorAggregate`).
- Familiarity with `langchain_core.messages` (`HumanMessage`, `AIMessage`, `RemoveMessage`).

## Concepts Covered

- Built-in `MessagesState` schema (replacing deprecated `MessageGraph`)
- `add_messages` internals: coercion, UUID assignment, upsert-by-ID, deletion
- `RemoveMessage(id=...)` and `REMOVE_ALL_MESSAGES`
- Multi-turn persistence with `InMemorySaver`
- Trimming/summarization concepts to prevent $O(N^2)$ token growth

## Lesson Contents

| File | Description |
| :--- | :--- |
| [README.md](./README.md) | Lesson overview, objectives, run commands, and navigation |
| [notes.md](./notes.md) | Comprehensive 19-section guide to `MessagesState`, `add_messages`, & `RemoveMessage` |
| [code/01_messages_state.py](./code/01_messages_state.py) | Offline chatbot subclassing `MessagesState` with `turn_count` |
| [code/02_add_messages.py](./code/02_add_messages.py) | Standalone demo of append, update-by-ID, and `RemoveMessage` |
| [references.md](./references.md) | Curated official docs and current (`>=1.0.0`) vs deprecated API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) focusing on how `add_messages` updates and removes messages by `id`.
2. Run [code/01_messages_state.py](./code/01_messages_state.py) to see `MessagesState` subclassing.
3. Run [code/02_add_messages.py](./code/02_add_messages.py) to observe ID upsert and `RemoveMessage`.
5. Proceed to [06 — Multiple State Schemas](../06-multiple-state-schemas/README.md).

## Running the Code

```bash
python 02-state-management/05-messages-state/code/01_messages_state.py
python 02-state-management/05-messages-state/code/02_add_messages.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Trim `02_add_messages.py` down to only the last 2 messages using `RemoveMessage`.
- **Intermediate:** Compile `01_messages_state.py` with `InMemorySaver()` and run 3 turns on the same `thread_id`.
- **Advanced:** Add a `summarize_and_prune` node that keeps only the most recent messages in state while storing a rolling `summary: str` of older turns.

**Outcome:** You will manage unbounded multi-turn chat histories safely, keeping both context windows and checkpoints lean.

## Navigation

- **Previous Lesson:** [04 — Reducers](../04-reducers/README.md)
- **Next Lesson:** [06 — Multiple State Schemas](../06-multiple-state-schemas/README.md)

## Official Documentation

- [MessagesState & `add_messages`](https://docs.langchain.com/oss/python/langgraph/graph-api#messagesstate)
- [LangGraph Add Memory](https://docs.langchain.com/oss/python/langgraph/add-memory)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
