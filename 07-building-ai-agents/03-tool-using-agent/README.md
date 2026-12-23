# 03 — Tool-Using Agent

> Part of [07 — Building AI Agents](../README.md).

## Overview

A ReAct loop is only as reliable as the **tools** it invokes and the **error handling** around them. This lesson focuses on designing tool-using agents that dispatch **multiple tools in parallel**, enforce **strict Pydantic argument schemas**, recover gracefully from **tool exceptions** via structured `ToolMessage` feedback, and prevent noisy or dangerous tool usage.

## Learning Objectives

- Design unambiguous, strongly typed `@tool` definitions optimized for LLM tool selection.
- Handle **parallel tool calls** cleanly inside `ToolNode`.
- Return **actionable tool errors** (instead of crashing the graph) using `ToolNode(handle_tool_errors=...)` so the agent can self-correct.
- Control tool blast radius with allowlists, read-only vs. mutating separation, and call caps.

## Prerequisites

- [02 — ReAct Agent](../02-react-agent/README.md)
- [06 — Tools and Tool Calling](../../06-tools-and-tool-calling/README.md)
- Python 3.10+ and `langgraph>=1.0.0`

## Concepts Covered

- Tool schema design (Pydantic `args_schema`, enums, docstrings)
- Parallel tool calling & fan-in inside `ToolNode`
- `handle_tool_errors` (boolean, custom string, or custom callable)
- Self-correction loop after invalid tool arguments or missing records
- Tool selection pitfalls (overlapping names, vague descriptions, huge payloads)

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section guide covering tool contracts, parallel dispatch, error recovery, and Q&A |
| [code/01_tool_using_agent.py](./code/01_tool_using_agent.py) | Offline agent demonstrating parallel tool calls AND error recovery via `ToolNode` |
| [references.md](./references.md) | Official LangChain/LangGraph docs and tool-design references |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) sections 1–6 to understand how `ToolNode` executes and reports tool results/errors.
2. Run [code/01_tool_using_agent.py](./code/01_tool_using_agent.py) to observe both parallel dispatch and self-correction after a `ValueError`.

## Running the Example

```bash
python code/01_tool_using_agent.py
```

*(Requires `langgraph>=1.0.0` and `langchain-core>=1.0.0`. No API keys or network required.)*

## Exercises Overview & Expected Outcomes

- **Beginner:** Tighten a tool's input contract using a Pydantic `BaseModel` with `Literal` / `Field` constraints.
- **Intermediate:** Write a custom `handle_tool_errors` formatter that distinguishes transient errors from permanent user errors.
- **Advanced:** Add a tool-allowlist filter node (or middleware concept) that blocks destructive tools unless a state flag allows them.

## Official Documentation

- [LangChain Agents (`create_agent`)](https://docs.langchain.com/oss/python/langchain/agents)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1)
