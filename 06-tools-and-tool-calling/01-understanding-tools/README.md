# 01 — Understanding Tools

> Part of [06 — Tools & Tool Calling](../README.md).

## Overview

This lesson introduces the **tool abstraction** and the **tool-calling protocol** in LangChain and LangGraph (`>=1.0.0`). You will learn how Python callables become JSON-Schema-backed `BaseTool` objects, how `bind_tools()` exposes them to a chat model, what `AIMessage.tool_calls` looks like, and how execution results return as `ToolMessage` objects matched by `tool_call_id`.

## Learning Objectives

- Distinguish between *tool definition*, *tool call generation* (by the LLM), and *tool execution* (by your application).
- Inspect a tool's `name`, `description`, `args`, and generated JSON Schema via `args_schema`.
- Bind tools to a chat model with `bind_tools()` and trace the full `HumanMessage` → `AIMessage` → `ToolMessage` → final `AIMessage` handshake.
- Verify `tool_call_id` correlation rules required by modern chat model providers.

## Prerequisites

- [05 — LLM Integration](../../05-llm-integration/README.md) (chat models, `BaseMessage`, `AIMessage`).
- Basic Python type hints and docstrings.

## Concepts Covered

- Why LLMs need tools (grounding, live data, deterministic computation, side effects).
- `BaseTool`, `@tool` metadata, and JSON Schema generation.
- `bind_tools()` and the provider-agnostic `ToolCall` dict (`name`, `args`, `id`, `type`).
- `ToolMessage` contract (`content`, `tool_call_id`, `name`, `status`, `artifact`).
- Schema-driven prompting: why docstrings and argument descriptions matter.

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Deep-dive 19-section technical guide with Mermaid diagram and interview Q&As |
| [code/01_understanding_tools.py](./code/01_understanding_tools.py) | Runnable offline example demonstrating tool schema inspection, `bind_tools`, and `ToolMessage` correlation |
| [references.md](./references.md) | Official docs, API references, and current vs deprecated API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) Sections 1–6 to master the tool-calling handshake.
2. Run and step through [01_understanding_tools.py](./code/01_understanding_tools.py).
4. Review interview Q&As in `notes.md` Section 18 before moving to [02 — Creating Custom Tools](../02-creating-custom-tools/README.md).

## Running the Example

```powershell
python 06-tools-and-tool-calling/01-understanding-tools/code/01_understanding_tools.py
```

> Runs completely offline using a deterministic fake chat model—no API keys or network access required. Requires `langgraph>=1.0.0` and `langchain>=1.0.0` (with `langchain-core>=1.0.0`) installed.

## Exercises Overview & Expected Outcomes

- **Beginner:** Define a new read-only tool and inspect its JSON Schema.
- **Intermediate:** Execute multiple tool calls manually and build correlated `ToolMessage` objects.
- **Advanced:** Build a schema-auditor utility validating descriptions, parameter types, and `tool_call_id` integrity.

## Official Documentation

- [LangChain Tools](https://docs.langchain.com/oss/python/langchain/tools)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
