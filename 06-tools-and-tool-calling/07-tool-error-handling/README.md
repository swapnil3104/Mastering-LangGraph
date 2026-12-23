# 07 — Tool Error Handling

> Part of [06 — Tools & Tool Calling](../README.md).

## Overview

In production, tools **will** fail: LLMs hallucinate bad arguments, external APIs time out or return HTTP 429/500, databases hiccup, and schema validations throw exceptions. If unhandled, a single transient error crashes your entire LangGraph workflow. This lesson covers **resilient tool error handling**: `ToolNode(handle_tool_errors=...)` modes, self-correction loops via `ToolMessage(status="error")`, custom error formatters, selective exception catching (fail-fast vs recoverable), and bounded retries with backoff.

## Learning Objectives

- Configure all five `handle_tool_errors` modes on `ToolNode` (`True`, `False`, `str`, `Exception` class/tuple, and custom callable).
- Design actionable error messages that let the LLM self-correct invalid arguments on the next turn.
- Distinguish **recoverable errors** (bad format, transient 503, missing record) from **fatal errors** (auth misconfiguration, programmer bugs).
- Combine transient retry wrappers (`wrap_tool_call` or tool-level retry) with safe fallback behavior.

## Prerequisites

- [03 — ToolNode](../03-tool-node/README.md).
- [04 — Tool-Calling Workflow](../04-tool-calling-workflow/README.md).

## Concepts Covered

- `ToolNode` `handle_tool_errors` parameter and `_default_handle_tool_errors`.
- `ToolMessage(status="error")` semantics.
- LLM self-correction loops (bad arg → error `ToolMessage` → corrected call → success).
- Selective exception handling (`ValueError`, `ToolException`) vs propagating critical exceptions.
- Bounded retries with backoff for transient failures inside `wrap_tool_call`.
- Never leaking stack traces, SQL queries, or secrets inside error messages sent to the LLM.

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Complete 19-section technical guide to resilient tool error handling |
| [code/01_tool_error_handling.py](./code/01_tool_error_handling.py) | Runnable offline example covering self-correction, all `handle_tool_errors` modes, selective fail-fast, and retry wrapper |
| [references.md](./references.md) | Official docs and current vs deprecated API guide |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) to learn recoverable vs fatal error taxonomy.
2. Run [01_tool_error_handling.py](./code/01_tool_error_handling.py).
4. Finish the module with [08 — External API Integration](../08-external-api-integration/README.md).

## Running the Example

```powershell
python 06-tools-and-tool-calling/07-tool-error-handling/code/01_tool_error_handling.py
```

> Runs completely offline without API keys. Requires `langgraph>=1.0.0` and `langchain>=1.0.0`.

## Exercises Overview & Expected Outcomes

- **Beginner:** Configure a custom callable `handle_tool_errors` formatter that strips sensitive details and suggests valid input formats.
- **Intermediate:** Build a `wrap_tool_call` retry wrapper retrying transient `TimeoutError` up to 2 times while immediately failing on `PermissionError`.
- **Advanced:** Add a circuit-breaker counter in state so 3 consecutive tool errors route gracefully to a human-escalation node.

## Official Documentation

- [LangGraph Graph API Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain Tools Guide](https://docs.langchain.com/oss/python/langchain/tools)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
