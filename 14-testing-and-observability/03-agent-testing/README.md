# 03 — Agent Testing

> Part of [14 — Testing & Observability](../README.md).

## Overview

Agent testing verifies multi-step **agent loops**—where a model decides which tools to call, receives `ToolMessage` results, iterates, and eventually stops. Using scripted fake chat models and trajectory assertions, you can deterministically test single-tool calls, ordered multi-tool sequences, final state invariants, and runaway-loop protection (`GraphRecursionError`) with zero LLM cost.

## Learning Objectives

- Inject deterministic fake chat models (`ScriptedFakeChatModel` / `GenericFakeChatModel`) into tool-calling agents.
- Assert exact visited-node paths via `stream(stream_mode="updates")`.
- Extract and validate tool-call trajectories and arguments from `AIMessage.tool_calls`.
- Verify multi-turn tool outputs are fed back into subsequent model invocations.
- Confirm `recursion_limit` halts infinite tool-calling loops cleanly with `GraphRecursionError`.

## Prerequisites

- Completion of [01 — Unit Testing](../01-unit-testing/README.md) and [02 — Integration Testing](../02-integration-testing/README.md).
- Understanding of `ToolNode`, `tools_condition`, `add_messages`, and `AIMessage.tool_calls`.

## Concepts Covered

- Deterministic scripted model replays for reproducible agent CI tests
- Single-tool and multi-tool ordered trajectory assertions
- Exact vs. unordered (subset/superset) trajectory matching strategies
- Inspecting full `AIMessage` / `ToolMessage` transcripts for argument fidelity
- Testing stop conditions and `GraphRecursionError` safety limits
- Relationship between `StateGraph` + `ToolNode` and `langchain.agents.create_agent`

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Detailed 19-section guide on deterministic agent loops, trajectories, and stop conditions |
| [code/01_agent_testing.py](./code/01_agent_testing.py) | Runnable offline agent test suite using scripted fake LLM turns and `ToolNode` |
| [references.md](./references.md) | Official docs for LangGraph testing, agent loops, and Current vs Deprecated APIs |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) to compare state assertions, output assertions, and trajectory assertions.
2. Run [code/01_agent_testing.py](./code/01_agent_testing.py) to verify single-tool, multi-tool, and recursion-limit scenarios.
3. Consult [references.md](./references.md) for current `langgraph>=1.0.0` and `langchain>=1.0.0` agent APIs.

## Running the Example

```bash
python 14-testing-and-observability/03-agent-testing/code/01_agent_testing.py
```

Or run with `pytest`:

```bash
pytest 14-testing-and-observability/03-agent-testing/code/01_agent_testing.py
```

## Expected Outcomes

- You can thoroughly test autonomous tool-calling loops offline before running more expensive live-model evaluations.

## Official Documentation

- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
