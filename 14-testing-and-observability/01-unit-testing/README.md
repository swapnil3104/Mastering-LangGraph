# 01 — Unit Testing

> Part of [14 — Testing & Observability](../README.md).

## Overview

Unit testing validates the smallest deterministic building blocks of a LangGraph application—individual node functions, conditional edge routers, custom state reducers, and `Command`-returning handlers—in complete isolation from checkpointers, external APIs, and live LLMs. Fast unit tests catch schema mismatches, routing bugs, and reducer edge cases in milliseconds on every commit.

## Learning Objectives

- Test LangGraph node functions directly with minimal `TypedDict` state dicts and verify returned state patches.
- Assert conditional edge routing logic across happy paths, boundary conditions, and fallback branches.
- Verify custom state reducers for idempotence, ordering, deduplication, and `None`/empty inputs.
- Validate `Command(update=..., goto=...)` return contracts without running the full graph.
- Keep unit tests fast, isolated, deterministic, and runnable offline with `pytest`.

## Prerequisites

- Basic Python `pytest` assertions and exception checks (`pytest.raises`).
- Understanding of `TypedDict` state schemas, `StateGraph`, `START` / `END`, reducers, and `Command`.

## Concepts Covered

- Isolating pure graph logic vs. compiling the full `StateGraph`
- Partial state patch assertions (`dict` return values from nodes)
- Boundary testing conditional routers and `Literal[...]` return annotations
- Custom reducer contracts (associativity, `None` handling, deduplication)
- `Command` update + dynamic routing contract checks
- Smoke-testing compiled node execution parity without checkpointers

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Detailed 19-section guide with Mermaid diagram, APIs, pitfalls, best practices, and Q&As |
| [code/01_unit_testing.py](./code/01_unit_testing.py) | Runnable offline unit tests for nodes, routers, reducers, `Command`, and graph parity |
| [references.md](./references.md) | Curated official LangGraph testing docs and Current vs Deprecated API notes |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) to understand why node-level tests complement compiled-graph tests.
2. Inspect and run [code/01_unit_testing.py](./code/01_unit_testing.py) locally.
3. Add a custom failing case in a local copy or `pytest` test file to see clear node-level failure diagnostics.
4. Review [references.md](./references.md) for current `langgraph>=1.0.0` API references.

## Running the Example

```bash
python 14-testing-and-observability/01-unit-testing/code/01_unit_testing.py
```

Or execute its `test_*` functions directly with `pytest`:

```bash
pytest 14-testing-and-observability/01-unit-testing/code/01_unit_testing.py
```

## Expected Outcomes

- You can decompose complex graph workflows into testable pure functions and injected dependencies.
- You can verify every router branch, reducer edge case, and `Command` contract offline in under a second.

## Official Documentation

- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
