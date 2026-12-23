# 13 — Advanced State Patterns

> Part of [12 — Advanced LangGraph](../README.md).

## Overview

A single flat `TypedDict` state schema works for toy graphs, but breaks down quickly in production: callers see internal scratchpad fields, subgraphs pollute parent state, and reducers leak implementation details across API boundaries. **Advanced state patterns** bring clean software-engineering encapsulation to LangGraph using **`input_schema` / `output_schema`**, **private node-to-node state**, **subgraph state mapping**, **Pydantic validation**, and **`Overwrite` resets**.

## Learning Objectives

- Separate a graph's public contract (`input_schema`, `output_schema`) from its internal working state (`OverallState`).
- Pass transient intermediate data between two nodes using **private state schemas** without exposing it to callers or downstream unrelated nodes.
- Compose **subgraphs with disjoint state schemas** via clean adapter wrapper nodes.
- Use **`Overwrite`** to cleanly reset or replace reducer-backed state channels.

## Prerequisites

- Familiarity with `StateGraph` and custom reducers ([06 — Custom Reducers](../06-custom-reducers/README.md)).
- Understanding of `Command` and runtime context ([03 — Dynamic Routing](../03-dynamic-routing/README.md), [05 — Runtime Context](../05-runtime-context/README.md)).

## Concepts Covered

- `StateGraph(OverallState, input_schema=InputState, output_schema=OutputState)`
- Private node-to-node state channels (`node(state: PrivateState)`)
- Subgraph schema isolation & adapter mapping
- Structured invariants (immutable/typed schemas, `NotRequired` / `total=False`)
- Clean state phase resets using `Overwrite`

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive notes on multi-schema encapsulation, private state, subgraph adapters, Mermaid diagrams, and interview Q&As |
| [code/01_advanced_state_patterns.py](./code/01_advanced_state_patterns.py) | Runnable offline demo combining `input_schema`/`output_schema`, private node state, disjoint subgraph adapter, and `Overwrite` |
| [references.md](./references.md) | Curated official docs and LangGraph `>=1.0.0` schema API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) focusing on the multi-schema boundary diagram.
2. Run the offline example:
   ```bash
   python code/01_advanced_state_patterns.py
   ```
3. Verify that the graph accepts **only** `InputState`, shares private scratch keys strictly internally, maps cleanly to a disjoint subgraph, and returns **only** `OutputState`.
4. Review [references.md](./references.md) for current `StateGraph` signatures.

## Expected Outcomes

After completing this topic, you can architect large, modular, maintainable LangGraph applications with strict API contracts and zero state-schema sprawl.

## Official Documentation

- [Use Graph API — Multiple Schemas & Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
