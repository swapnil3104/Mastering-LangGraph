# 03 — Dynamic Routing

> Part of [12 — Advanced LangGraph](../README.md).

## Overview

Dynamic routing moves LangGraph beyond static `add_edge` wiring. Using **`Command(goto=..., update=...)`** and **`Send(node, arg)`**, nodes decide both *what state changes to apply* and *which downstream node(s) to execute next* at runtime—enabling supervisor handoffs, variable-length map-reduce fan-out, and subgraph-to-parent jumps.

## Learning Objectives

- Replace separate node + conditional-edge router pairs with atomic `Command(goto=..., update=...)` returns.
- Fan out variable-length workloads dynamically using `Send` and merge results cleanly with reducers.
- Route from inside a subgraph back to a parent graph node using `Command(goto=..., graph=Command.PARENT)`.
- Keep graph topology drawable and inspectable by annotating `Command[Literal[...]]` return types.

## Prerequisites

- Understanding of the Pregel superstep model ([01 — Runtime and Execution](../01-runtime-and-execution/README.md)).
- Familiarity with `StateGraph`, conditional edges, `TypedDict`, and `Annotated` reducers.

## Concepts Covered

- Static edges vs. `add_conditional_edges` vs. `Command` vs. `Send`
- Atomic state update + navigation via `Command`
- Dynamic map-reduce fan-out/fan-in with `Send`
- Cross-graph routing with `Command.PARENT`
- Type-annotated destinations (`Command[Literal["a", "b"]]`) and edge visualization

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive notes on `Command`, `Send`, map-reduce, parent routing, Mermaid diagrams, and interview Q&As |
| [code/01_dynamic_routing.py](./code/01_dynamic_routing.py) | Runnable offline demo of `Command` triage, `Send` map-reduce, and `Command.PARENT` subgraph routing |
| [references.md](./references.md) | Curated official docs and LangGraph `>=1.0.0` vs. deprecated routing API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md), paying close attention to the decision table comparing conditional edges, `Command`, and `Send`.
2. Run the offline example:
   ```bash
   python code/01_dynamic_routing.py
   ```
3. Inspect how `Send` spawns isolated task payloads while the parent reducer aggregates outputs at the barrier.
4. Review [references.md](./references.md) for current `langgraph.types` signatures.

## Expected Outcomes

After completing this topic, you can implement dynamic triage routers, variable-width map-reduce pipelines, and multi-agent supervisor/subgraph handoffs cleanly without redundant routing boilerplate.

## Official Documentation

- [Use Graph API — Command & Send](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
