# 08 — Conversation History

> Part of [08 — Memory & Persistence](../README.md).

Learn how to keep multi-turn LangGraph conversations **fast, accurate, and within token budgets** using `trim_messages`, `RemoveMessage`, `REMOVE_ALL_MESSAGES`, and **rolling summarization**.

---

## Learning Objectives

- Distinguish **view-time trimming** (`trim_messages`) from **state-level deletion** (`RemoveMessage`, `REMOVE_ALL_MESSAGES`).
- Extend `MessagesState` with a `summary` field and trigger conditional compaction nodes once history crosses a threshold.
- Preserve system prompts and valid human/AI/tool turn boundaries when trimming messages.
- Reset an entire thread's messages cleanly with `RemoveMessage(id=REMOVE_ALL_MESSAGES)`.

## Prerequisites

- Completion of [01 — Short-Term Memory](../01-short-term-memory/README.md) and [05 — State Persistence](../05-state-persistence/README.md).
- Basic understanding of LLM context windows and token budgets.
- Python 3.10+ with `langgraph>=1.0.0` and `langchain-core>=1.0.0`.

## Concepts Covered

- `trim_messages` (`max_tokens`, `strategy="last"`, `token_counter`, `include_system`, `allow_partial`, `start_on="human"`)
- `RemoveMessage(id=...)` with the `add_messages` reducer
- `REMOVE_ALL_MESSAGES` sentinel for full history resets
- Rolling summarization pattern (`ChatState(MessagesState)` + `summary: str`)
- Tool-call message pair safety during trimming/pruning

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide covering trimming, deletion, summarization, Mermaid diagram, and Q&A |
| [`code/01_conversation_history.py`](./code/01_conversation_history.py) | Offline runnable example with `trim_messages`, auto-summarization, `RemoveMessage`, and full reset |
| [references.md](./references.md) | Official docs and Current vs. Deprecated API notes |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) to compare trimming vs. deletion vs. summarization.
2. Run [`code/01_conversation_history.py`](./code/01_conversation_history.py) and watch message count shrink after compaction.
4. Review [references.md](./references.md) for current `langgraph>=1.0.0` APIs.

## Run the Example

```bash
python 08-memory-and-persistence/08-conversation-history/code/01_conversation_history.py
```

## Exercises Overview & Expected Outcomes

You will preserve paired tool calls when pruning, tune token-budget trimming windows, and implement an archival pattern that saves compacted transcripts to an `InMemoryStore` before removing them from state.

## Official Documentation

- [LangGraph Add Memory Guide](https://docs.langchain.com/oss/python/langgraph/add-memory)
- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)
