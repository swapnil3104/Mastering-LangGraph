# 06 — Message Handling

> Part of [05 — LLM Integration](../README.md).

## Overview

Multi-turn LangGraph applications revolve around lists of messages—system instructions, human inputs, assistant replies, and tool results. Without disciplined message handling, histories grow without bound, blow past context windows, break provider role rules, or leave orphaned `ToolMessage`s. This lesson covers `MessagesState`, `add_messages`, `trim_messages`, `RemoveMessage`, and rolling summarization.

## Learning Objectives

- Distinguish `SystemMessage`, `HumanMessage`, `AIMessage`, `ToolMessage`, and `RemoveMessage`.
- Manage append, update-by-ID, and deletion semantics using LangGraph's `add_messages` reducer.
- Keep context windows bounded with `trim_messages()` without breaking system prompts or tool-call pairs.
- Delete stale messages safely using `RemoveMessage(id=...)` and `REMOVE_ALL_MESSAGES`.
- Apply a rolling summary + recent window pattern for long-running conversations.

## Prerequisites

- Completion of [01 — LLM Fundamentals](../01-llm-fundamentals/README.md) and [03 — Prompt Templates](../03-prompt-templates/README.md).
- Understanding of LangGraph state reducers from [04 — Workflows and Control Flow](../../04-workflows-and-control-flow/README.md).

## Concepts Covered

- Message taxonomy & message IDs (deduplication / overwrite-in-place).
- `MessagesState` and `add_messages` vs plain `operator.add`.
- `trim_messages(strategy="last", include_system=True, start_on="human", ...)`.
- `RemoveMessage(id=msg.id)` and `RemoveMessage(id=REMOVE_ALL_MESSAGES)`.
- Rolling summarization to preserve long-term context while controlling token cost.

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section technical guide with Mermaid memory-compaction diagram and interview Q&A |
| [code/01_message_handling.py](./code/01_message_handling.py) | Offline-runnable LangGraph demonstrating `MessagesState`, `add_messages` upsert, `trim_messages`, `RemoveMessage`, and summarization |
| [references.md](./references.md) | Official message docs and Current vs Deprecated API table |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md), paying special attention to why `add_messages` beats `operator.add` and tool-call pairing rules.
2. Run [code/01_message_handling.py](./code/01_message_handling.py).
4. Continue to [07 — Model Providers](../07-model-providers/README.md).

## Running the Example

```bash
# Optional: install dependencies to execute live against LangGraph
pip install "langgraph>=1.0.0" "langchain>=1.0.0" "langchain-core>=1.0.0"

# Runs offline with a deterministic fake chat model by default
python code/01_message_handling.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Demonstrate in-place message update by matching `id` using `add_messages`.
- **Intermediate:** Configure `trim_messages()` with `include_system=True` and `start_on="human"`, proving an `AIMessage(tool_calls=...)` / `ToolMessage` pair is never split awkwardly.
- **Advanced:** Build a conversation-compaction node that summarizes older messages into `state["summary"]` and deletes the archived messages using `RemoveMessage(id=...)` once history exceeds a threshold.

Outcome: Your multi-turn graphs remain coherent, cost-bounded, and compliant with strict provider message-ordering rules.

## Official Documentation

- [LangChain Messages](https://docs.langchain.com/oss/python/langchain/messages)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
