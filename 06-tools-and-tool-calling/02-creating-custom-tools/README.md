# 02 — Creating Custom Tools

> Part of [06 — Tools & Tool Calling](../README.md).

## Overview

In production systems, simple `@tool` functions are only the starting point. This lesson covers **robust tool authoring**: explicit Pydantic `args_schema` validation, `StructuredTool.from_function()`, hiding sensitive or session-scoped parameters from the LLM using **`InjectedToolArg`**, **`InjectedState`**, and **`ToolRuntime`**, plus returning dual payloads via `response_format="content_and_artifact"`.

## Learning Objectives

- Author strongly validated tools using `@tool(args_schema=...)` and Pydantic v2 `Field` constraints.
- Construct tools dynamically from existing functions using `StructuredTool.from_function()`.
- Keep secrets, tenant IDs, and conversation state hidden from the LLM using `InjectedToolArg`, `InjectedState`, and `ToolRuntime`.
- Separate LLM-visible summaries from application artifacts using `response_format="content_and_artifact"`.

## Prerequisites

- [01 — Understanding Tools](../01-understanding-tools/README.md).
- Basic Pydantic v2 (`BaseModel`, `Field`, validators).

## Concepts Covered

- `@tool` vs `StructuredTool.from_function()` vs subclassing `BaseTool`.
- Pydantic `args_schema` with numeric bounds, enums/`Literal`, and regex patterns.
- `InjectedToolArg` (caller-injected arguments hidden from JSON Schema).
- `InjectedState` and `InjectedStore` (LangGraph-injected graph state & persistent store).
- `ToolRuntime` (unified LangChain/LangGraph 1.0 runtime object providing `.state`, `.context`, `.store`, `.config`, `.stream_writer`).
- `response_format="content_and_artifact"` and `return_direct=True`.

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Deep-dive 19-section guide covering custom tool authoring & runtime injection |
| [code/01_creating_custom_tools.py](./code/01_creating_custom_tools.py) | Runnable offline example with Pydantic `args_schema`, `StructuredTool`, `InjectedToolArg`, `InjectedState`, `ToolRuntime`, and artifacts |
| [references.md](./references.md) | Official documentation and current vs deprecated API guide |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) focusing on Sections 4–9 (especially hidden runtime injection).
2. Run and inspect [01_creating_custom_tools.py](./code/01_creating_custom_tools.py).
4. Continue to [03 — Tool Node](../03-tool-node/README.md).

## Running the Example

```powershell
python 06-tools-and-tool-calling/02-creating-custom-tools/code/01_creating_custom_tools.py
```

> Runs completely offline without API keys. Requires `langgraph>=1.0.0`, `langchain>=1.0.0`, and `pydantic>=2.0.0`.

## Exercises Overview & Expected Outcomes

- **Beginner:** Wrap an existing Python helper with `StructuredTool.from_function()` and a Pydantic schema.
- **Intermediate:** Convert an insecure `user_id`-accepting tool to use `InjectedToolArg` and verify `user_id` is absent from the JSON Schema.
- **Advanced:** Build a `content_and_artifact` analytics tool using `ToolRuntime` context and `InjectedState`.

## Official Documentation

- [LangChain Tools](https://docs.langchain.com/oss/python/langchain/tools)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
