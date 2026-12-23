# 03 — ToolNode

> Part of [06 — Tools & Tool Calling](../README.md).

## Overview

Rather than hand-writing boilerplate loops to parse `AIMessage.tool_calls`, dispatch functions, handle parallel execution, inject state, and construct `ToolMessage`s, LangGraph provides **`ToolNode`** (`from langgraph.prebuilt import ToolNode`). This lesson explains how `ToolNode` works internally, how to invoke it standalone or inside a `StateGraph`, how to customize `messages_key`, `handle_tool_errors`, and `wrap_tool_call`, and how tools update graph state via `Command`.

## Learning Objectives

- Configure and execute `ToolNode` both standalone and inside a `StateGraph`.
- Explain how `ToolNode` runs multiple `tool_calls` in parallel and preserves `tool_call_id` mapping.
- Use `messages_key` for custom state schemas.
- Intercept tool execution for logging, guardrails, or retries using `wrap_tool_call`.
- Return state updates directly from tools using `langgraph.types.Command` + `InjectedToolCallId`.

## Prerequisites

- [01 — Understanding Tools](../01-understanding-tools/README.md).
- [02 — Creating Custom Tools](../02-creating-custom-tools/README.md).

## Concepts Covered

- `ToolNode` constructor parameters (`tools`, `name`, `tags`, `handle_tool_errors`, `messages_key`, `wrap_tool_call`, `awrap_tool_call`).
- Parallel execution semantics (sync thread pool vs async `asyncio.gather`).
- Automatic injection of `InjectedState`, `InjectedStore`, `InjectedToolCallId`, and `ToolRuntime`.
- `Command(update={...})` inside tools to mutate non-message state safely.
- Error handling defaults (`_default_handle_tool_errors`).

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Complete 19-section technical guide to `ToolNode` |
| [code/01_tool_node.py](./code/01_tool_node.py) | Runnable offline example covering standalone `ToolNode`, parallel calls, `wrap_tool_call`, `InjectedState`, and `Command` |
| [references.md](./references.md) | Official docs and current vs deprecated API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) to understand `ToolNode` execution, injection, and wrapper hooks.
2. Run [01_tool_node.py](./code/01_tool_node.py).
4. Proceed to [04 — Tool-Calling Workflow](../04-tool-calling-workflow/README.md).

## Running the Example

```powershell
python 06-tools-and-tool-calling/03-tool-node/code/01_tool_node.py
```

> Runs completely offline with zero API keys. Requires `langgraph>=1.0.0` and `langchain>=1.0.0`.

## Exercises Overview & Expected Outcomes

- **Beginner:** Run `ToolNode` directly on a synthetic `AIMessage` containing two tool calls.
- **Intermediate:** Add a `wrap_tool_call` middleware that logs latency and blocks a restricted tool call.
- **Advanced:** Build a custom-state `ToolNode(messages_key="chat_history")` with a tool returning `Command(update=...)`.

## Official Documentation

- [LangGraph Graph API Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Tools](https://docs.langchain.com/oss/python/langchain/tools)
