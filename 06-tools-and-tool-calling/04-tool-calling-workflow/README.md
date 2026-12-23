# 04 — Tool-Calling Workflow

> Part of [06 — Tools & Tool Calling](../README.md).

## Overview

Individual tools and `ToolNode` come alive when wired into a **cyclic tool-calling workflow**. This lesson covers the canonical LangGraph loop (`START -> model -> tools_condition -> tools -> model -> END`), multi-step tool chaining (where Tool B depends on Tool A's output), recursion/step limits to prevent infinite loops, and how custom `StateGraph` loops compare to **`langchain.agents.create_agent`** (`>=1.0.0`).

## Learning Objectives

- Build a complete cyclic tool-calling `StateGraph` using `MessagesState`, `ToolNode`, and `tools_condition`.
- Trace multi-step tool chaining where the model calls Tool A, inspects its `ToolMessage`, then calls Tool B, and finally synthesizes an answer.
- Guard workflows against infinite tool loops with `recursion_limit` and explicit step counters.
- Know when to use `langchain.agents.create_agent` versus a custom `StateGraph` loop.

## Prerequisites

- [01 — Understanding Tools](../01-understanding-tools/README.md).
- [02 — Creating Custom Tools](../02-creating-custom-tools/README.md).
- [03 — ToolNode](../03-tool-node/README.md).

## Concepts Covered

- Cyclic graph topology (`model` ↔ `tools`).
- `tools_condition` prebuilt router (`"tools"` vs `"__end__"`).
- Multi-step sequential reasoning loops (chain of observations).
- Loop guards (`config={"recursion_limit": ...}` and custom state counters).
- Custom `StateGraph` vs `langchain.agents.create_agent` (replacing deprecated `create_react_agent`).

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide with Mermaid sequence & flowchart diagrams |
| [code/01_tool_calling_workflow.py](./code/01_tool_calling_workflow.py) | Runnable offline multi-step `StateGraph` + `tools_condition` + `ToolNode` workflow with loop guard |
| [references.md](./references.md) | Official docs and current vs deprecated API guide |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) Sections 1–7 to master `tools_condition` and loop termination.
2. Run [01_tool_calling_workflow.py](./code/01_tool_calling_workflow.py) and inspect the multi-step trace.
4. Continue to [05 — Multiple Tools](../05-multiple-tools/README.md).

## Running the Example

```powershell
python 06-tools-and-tool-calling/04-tool-calling-workflow/code/01_tool_calling_workflow.py
```

> Runs completely offline using a deterministic multi-step fake chat model. Requires `langgraph>=1.0.0` and `langchain>=1.0.0`.

## Exercises Overview & Expected Outcomes

- **Beginner:** Wire a single-tool `StateGraph` using `MessagesState`, `ToolNode`, and `tools_condition`.
- **Intermediate:** Add a `max_tool_steps` counter in custom state that gracefully stops runaway loops before hitting `recursion_limit`.
- **Advanced:** Insert a `human_review` or `policy_check` node between `model` and `tools` for sensitive actions.

## Official Documentation

- [LangGraph Graph API Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain Agents Guide](https://docs.langchain.com/oss/python/langchain/agents)
- [LangChain Tools Guide](https://docs.langchain.com/oss/python/langchain/tools)
