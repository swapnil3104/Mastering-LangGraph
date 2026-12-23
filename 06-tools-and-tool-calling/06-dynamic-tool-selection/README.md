# 06 — Dynamic Tool Selection

> Part of [06 — Tools & Tool Calling](../README.md).

## Overview

Binding all 50 or 200 enterprise tools to every LLM call wastes thousands of input tokens, slows down inference, weakens tool-selection accuracy, and creates authorization risks (exposing admin tools to guest users). **Dynamic tool selection** solves this by selecting and binding only the **relevant, authorized subset** of tools per request, user role, workflow stage, or semantic query.

## Learning Objectives

- Dynamically filter and call `llm.bind_tools(selected_tools)` inside a LangGraph model node based on runtime state/context.
- Implement **Role-Based Access Control (RBAC)** so unauthorized tools are never even visible to the LLM.
- Build a lightweight **query-based tool retriever** (keyword/tag or embedding similarity) to shrink large tool catalogs.
- Guard tool execution in `ToolNode` so unauthorized calls are rejected even if somehow injected.

## Prerequisites

- [04 — Tool-Calling Workflow](../04-tool-calling-workflow/README.md).
- [05 — Multiple Tools](../05-multiple-tools/README.md).

## Concepts Covered

- Static vs dynamic `bind_tools()` inside graph nodes.
- RBAC / permission-tier filtering (`viewer`, `support`, `admin`).
- Workflow-stage gating (read tools in planning stage, write tools only after confirmation).
- Semantic / lexical tool retrieval (`top_k` relevant tools).
- Defense-in-depth: filtering at **both** model-binding time *and* execution time (`wrap_tool_call`).

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Complete 19-section guide to dynamic tool selection & RBAC |
| [code/01_dynamic_tool_selection.py](./code/01_dynamic_tool_selection.py) | Runnable offline example combining RBAC filtering, keyword/tag retrieval, dynamic `bind_tools`, and execution-time enforcement |
| [references.md](./references.md) | Official docs and current vs deprecated API guide |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) Sections 1–9 (especially defense-in-depth).
2. Run [01_dynamic_tool_selection.py](./code/01_dynamic_tool_selection.py) and compare viewer vs admin traces.
4. Continue to [07 — Tool Error Handling](../07-tool-error-handling/README.md).

## Running the Example

```powershell
python 06-tools-and-tool-calling/06-dynamic-tool-selection/code/01_dynamic_tool_selection.py
```

> Runs completely offline without API keys. Requires `langgraph>=1.0.0` and `langchain>=1.0.0`.

## Exercises Overview & Expected Outcomes

- **Beginner:** Add a `"finance"` role that unlocks `billing_get_invoice` while keeping `admin_reset_password` hidden.
- **Intermediate:** Gate write tools behind a boolean `state["user_confirmed"]` flag so they only appear after explicit confirmation.
- **Advanced:** Replace keyword/tag matching with cosine similarity over simple n-gram or embedding vectors returning the `top_k=3` closest tools.

## Official Documentation

- [LangChain Tools Guide](https://docs.langchain.com/oss/python/langchain/tools)
- [LangChain Agents Guide](https://docs.langchain.com/oss/python/langchain/agents)
- [LangGraph Graph API Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
