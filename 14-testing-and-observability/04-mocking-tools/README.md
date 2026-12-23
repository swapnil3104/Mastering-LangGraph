# 04 — Mocking Tools

> Part of [14 — Testing & Observability](../README.md).

## Overview

Real `@tool` functions talk to databases, payment gateways, email servers, and HTTP APIs—making tests slow, flaky, expensive, and potentially destructive. Mocking and dependency-injecting tools lets you verify exact call arguments, simulate timeouts and 5xx errors, test `ToolNode(handle_tool_errors=True)` recovery paths, and validate retry logic completely offline.

## Learning Objectives

- Wrap injectable client callables inside `@tool` factories for effortless test substitution.
- Use `unittest.mock.MagicMock` and `AsyncMock` to spy on arguments and call counts.
- Simulate timeouts, rate limits, malformed payloads, and transient failures via fault injection.
- Verify `ToolNode(handle_tool_errors=True)` emits `ToolMessage(status="error")` instead of crashing the graph.
- Test stateful flaky dependencies that fail once and recover on retry.

## Prerequisites

- Completion of [03 — Agent Testing](../03-agent-testing/README.md).
- Basic familiarity with Python's `unittest.mock` (`MagicMock`, `AsyncMock`, `patch`, `monkeypatch`).

## Concepts Covered

- Tool factory dependency injection vs. monkeypatching module globals
- Spies, stubs, fakes, and mocks in agentic test suites
- `ToolNode` `handle_tool_errors` behavior (`True`, custom string, custom callable)
- Error `ToolMessage` propagation back to the model node
- Fault injection (timeouts, HTTP 503, schema drift, empty results)
- Preventing accidental real network calls in CI

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Detailed 19-section guide on tool isolation, `ToolNode` error handling, and fault injection |
| [code/01_mocking_tools.py](./code/01_mocking_tools.py) | Runnable offline examples of DI tool mocks, timeout recovery, and flaky retry tests |
| [references.md](./references.md) | Official LangGraph testing docs and Current vs Deprecated API notes |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) comparing fakes, stubs, mocks, and dependency injection factories.
2. Execute [code/01_mocking_tools.py](./code/01_mocking_tools.py) to verify happy-path spy, timeout error, and retry recovery tests.
3. Check [references.md](./references.md) for current `ToolNode` and testing references.

## Running the Example

```bash
python 14-testing-and-observability/04-mocking-tools/code/01_mocking_tools.py
```

Or run with `pytest`:

```bash
pytest 14-testing-and-observability/04-mocking-tools/code/01_mocking_tools.py
```

## Expected Outcomes

- Your agent test suites never mutate real data, hit external rate limits, or depend on third-party uptime.

## Official Documentation

- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
