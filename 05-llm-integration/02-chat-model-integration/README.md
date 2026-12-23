# 02 — Chat Model Integration

> Part of [05 — LLM Integration](../README.md).

## Overview

Modern LangChain (`>=1.0.0`) and LangGraph (`>=1.0.0`) standardize every LLM behind a single `BaseChatModel` interface initialized via `init_chat_model()`. This lesson teaches how to plug chat models into LangGraph nodes cleanly using dependency injection, invoke them synchronously/asynchronously/in batches, stream individual tokens with `stream_mode="messages"`, and keep unit tests fast and deterministic.

## Learning Objectives

- Initialize any supported provider with `init_chat_model("provider:model-name", ...)`.
- Compare `invoke()`, `ainvoke()`, `batch()`, and `stream()` execution modes inside LangGraph nodes.
- Stream live LLM tokens out of a compiled graph using `graph.stream(..., stream_mode="messages")`.
- Inject chat models into graph builder functions for effortless offline testing and provider swapping.
- Pass runtime config safely via `RunnableConfig` without storing unserializable model objects in graph state.

## Prerequisites

- Completion of [01 — LLM Fundamentals](../01-llm-fundamentals/README.md).
- Familiarity with `MessagesState` and node functions returning partial state dicts.

## Concepts Covered

- `init_chat_model()` unified factory and provider prefix syntax.
- `BaseChatModel` Runnable interface (`invoke`, `ainvoke`, `batch`, `stream`, `astream`).
- Token streaming via `AIMessageChunk` and LangGraph `stream_mode="messages"`.
- Node factory / closure dependency injection vs global singletons.
- Keeping graph state JSON/checkpoint-serializable (never storing model clients in state).

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide with Mermaid architecture diagram and interview Q&A |
| [code/01_chat_model_integration.py](./code/01_chat_model_integration.py) | Offline-runnable LangGraph demonstrating DI node factory, `invoke`, `batch`, and `stream_mode="messages"` |
| [references.md](./references.md) | Curated official docs and Current vs Deprecated API table |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md), paying special attention to the streaming flow and DI pattern.
2. Run [code/01_chat_model_integration.py](./code/01_chat_model_integration.py) and observe how `AIMessageChunk` events arrive.
4. Review [references.md](./references.md), then advance to [03 — Prompt Templates](../03-prompt-templates/README.md).

## Running the Example

```bash
# Optional: install dependencies to execute live against LangGraph
pip install "langgraph>=1.0.0" "langchain>=1.0.0" "langchain-core>=1.0.0"

# Runs offline with a deterministic streaming mock chat model by default
python code/01_chat_model_integration.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Wrap `init_chat_model()` behind a helper that supports offline mock fallback when no API key is set.
- **Intermediate:** Filter `stream_mode="messages"` output by `metadata["langgraph_node"]` so only user-facing nodes stream.
- **Advanced:** Build an async multi-node graph using `ainvoke()` and `asyncio.gather()` or `batch()` for concurrent sub-queries.

Outcome: You can integrate any chat model cleanly into LangGraph nodes with streaming, batching, and full testability.

## Official Documentation

- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangChain Messages](https://docs.langchain.com/oss/python/langchain/messages)
