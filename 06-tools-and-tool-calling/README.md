# 🛠️ 06 — Tools & Tool Calling

> **Module Status:** Complete — 8 structured lessons with deep-dive notes, runnable offline Python examples (`langgraph>=1.0.0`, `langchain>=1.0.0`), exercises, and curated references.

Turn LLMs from passive text generators into action-taking systems using **`@tool`**, **`StructuredTool`**, **`bind_tools`**, **`ToolNode`**, **`tools_condition`**, **injected runtime state (`InjectedState`, `InjectedToolArg`, `ToolRuntime`)**, **dynamic tool selection**, **resilient error handling**, **external API integration**, and **MCP (Model Context Protocol) adapters**.

## 🎯 Overview

Large Language Models can reason over text and emit structured JSON, but they cannot directly query databases, call REST APIs, run calculations, or read live system state. **Tool calling** bridges that gap by letting models emit structured tool invocation requests (`tool_calls`) that your LangGraph application validates, authorizes, executes, and feeds back as `ToolMessage` observations.

In this module, you progress systematically from understanding what a tool schema is, to authoring safe custom tools, executing them with `ToolNode`, wiring full cyclic tool-calling graphs, handling multiple and dynamic tools, recovering gracefully from errors, and integrating external APIs and MCP servers.

## 🎓 Learning Objectives

By completing this module, you will be able to:

- Explain the end-to-end tool-calling protocol (`bind_tools` → `AIMessage.tool_calls` → tool execution → `ToolMessage`).
- Create well-documented, strictly validated custom tools using `@tool`, Pydantic `args_schema`, `StructuredTool`, `InjectedToolArg`, `InjectedState`, and `ToolRuntime`.
- Execute single and parallel tool calls reliably with `ToolNode` and route cyclic graphs with `tools_condition`.
- Orchestrate complete tool-calling workflows using both custom `StateGraph` loops and `langchain.agents.create_agent`.
- Manage multiple competing tools without confusion and dynamically filter or retrieve tools per turn/context.
- Implement production-grade tool error handling with `handle_tool_errors`, `wrap_tool_call`, retries, timeouts, and structured error feedback.
- Integrate external HTTP APIs safely (timeouts, auth via runtime context, rate limiting, mocks for offline tests) and connect MCP servers via `langchain-mcp-adapters`.

## 📋 Prerequisites

- Solid Python 3.11+ knowledge (type hints, decorators, `TypedDict`, Pydantic v2 models, `asyncio` basics).
- Completion of [05 — LLM Integration](../05-llm-integration/README.md) (chat models, message types, structured outputs, `bind_tools`).
- Familiarity with LangGraph basics: `StateGraph`, `MessagesState`, reducers (`add_messages`), nodes, edges, and conditional edges.
- Local environment with `langgraph>=1.0.0`, `langchain>=1.0.0`, and `pydantic>=2.0.0` to run the offline Python scripts (no API keys required).

## 🗺️ Tool-Calling Execution Cycle

```mermaid
flowchart LR
    U["User Input (HumanMessage)"] --> M["Model Node (llm.bind_tools)"]
    M --> C{"tools_condition\ntool_calls present?"}
    C -- "tools" --> T["ToolNode\n(Validate • Inject • Execute • Guard Errors)"]
    T --> TM["ToolMessage(s)\n(tool_call_id matched)"]
    TM --> M
    C -- "__end__" --> END((END))
```

## 📚 Module Navigation

| # | Subtopic Folder | Focus Areas | Runnable Example |
| :---: | :--- | :--- | :--- |
| 1 | [01-understanding-tools/](./01-understanding-tools/README.md) | Tool abstraction, JSON Schema generation, `tool_calls`, `ToolMessage`, `bind_tools` | [01_understanding_tools.py](./01-understanding-tools/code/01_understanding_tools.py) |
| 2 | [02-creating-custom-tools/](./02-creating-custom-tools/README.md) | `@tool`, `StructuredTool`, Pydantic `args_schema`, `InjectedToolArg`, `InjectedState`, `ToolRuntime` | [01_creating_custom_tools.py](./02-creating-custom-tools/code/01_creating_custom_tools.py) |
| 3 | [03-tool-node/](./03-tool-node/README.md) | `ToolNode`, parallel execution, `messages_key`, `wrap_tool_call`, `Command` updates | [01_tool_node.py](./03-tool-node/code/01_tool_node.py) |
| 4 | [04-tool-calling-workflow/](./04-tool-calling-workflow/README.md) | Full `StateGraph` + `tools_condition` loop, multi-step chaining, `create_agent` comparison | [01_tool_calling_workflow.py](./04-tool-calling-workflow/code/01_tool_calling_workflow.py) |
| 5 | [05-multiple-tools/](./05-multiple-tools/README.md) | Parallel vs sequential calls, disambiguation, tool naming, namespaces, result aggregation | [01_multiple_tools.py](./05-multiple-tools/code/01_multiple_tools.py) |
| 6 | [06-dynamic-tool-selection/](./06-dynamic-tool-selection/README.md) | Runtime tool binding, role-based filtering, semantic tool retrieval, middleware patterns | [01_dynamic_tool_selection.py](./06-dynamic-tool-selection/code/01_dynamic_tool_selection.py) |
| 7 | [07-tool-error-handling/](./07-tool-error-handling/README.md) | `handle_tool_errors` modes, self-correction loops, retries, `ToolException`, safe fallbacks | [01_tool_error_handling.py](./07-tool-error-handling/code/01_tool_error_handling.py) |
| 8 | [08-external-api-integration/](./08-external-api-integration/README.md) | Mocked REST/HTTP clients, auth injection, rate limiting, response normalization, MCP adapters | [01_external_api_integration.py](./08-external-api-integration/code/01_external_api_integration.py) |

## 🧭 Recommended Learning Sequence

1. **Foundations (Lessons 01–02):** Understand how LLMs emit tool calls and how to design crisp, secure tool schemas with runtime injection.
2. **Execution Mechanics (Lessons 03–04):** Learn how `ToolNode` executes calls and wire complete cyclic workflows with `tools_condition`.
3. **Scaling Toolkits (Lessons 05–06):** Handle multiple simultaneous tools cleanly and restrict or dynamically select tools to keep context lean and secure.
4. **Production Readiness (Lessons 07–08):** Harden tool execution against failures and connect safely to real HTTP APIs and MCP servers.

> **Version Note (`>=1.0.0`):** LangGraph/LangChain 1.0+ recommends **`langchain.agents.create_agent`** for high-level prebuilt agents (replacing deprecated `langgraph.prebuilt.create_react_agent`). For custom graph control, **`ToolNode`** and **`tools_condition`** remain the standard building blocks in `langgraph.prebuilt`.

## 🏆 Module Outcomes

After finishing all lessons and exercises, you will have built and verified offline reference implementations covering:

- Schema introspection and manual vs automated tool invocation.
- Pydantic-validated custom tools with hidden runtime/state injection.
- Parallel tool execution and error-guarded `ToolNode` pipelines.
- Multi-step tool-calling loops with strict `tool_call_id` correlation.
- Dynamic per-request tool catalogs and role-based access control.
- Fault-tolerant tools with retry logic and LLM self-correction.
- Normalized, mock-tested external API tool wrappers ready for production HTTP clients and MCP integration.

## 🔗 Module Navigation & Official Documentation

- [Previous: 05-llm-integration](../05-llm-integration/README.md) • [Next: 07-building-ai-agents](../07-building-ai-agents/README.md)
- [LangChain Tools Documentation](https://docs.langchain.com/oss/python/langchain/tools)
- [LangChain Agents Documentation](https://docs.langchain.com/oss/python/langchain/agents)
- [LangChain MCP Documentation](https://docs.langchain.com/oss/python/langchain/mcp)
- [LangGraph Graph API Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
