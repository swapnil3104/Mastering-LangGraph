# 06 — Custom Reducers

> Part of [12 — Advanced LangGraph](../README.md).

## Overview

In LangGraph, **reducers** define how concurrent or sequential updates merge into a single state channel at each superstep barrier. While `operator.add` works for simple append-only lists, production graphs often need **deduplication**, **deep dictionary merges**, **capped top-k windows**, **monotonic counters/scores**, and selective **resets or replacements** via `Overwrite`.

## Learning Objectives

- Understand the exact reducer signature `(existing, update) -> merged` and channel initialization behavior.
- Write **associative**, **commutative** (when parallel order shouldn't matter), and **idempotent** custom reducers.
- Implement production reducers: deduplicated ordered lists, shallow/deep dict merge, bounded sliding windows, and monotonic max.
- Bypass reducers cleanly with **`Overwrite`** from `langgraph.types`.

## Prerequisites

- Understanding of supersteps and barriers ([01 — Runtime and Execution](../01-runtime-and-execution/README.md)).
- Familiarity with `typing.Annotated` and `TypedDict`.

## Concepts Covered

- Default `LastValue` vs. `BinaryOperatorAggregate` reducer channels
- Algebraic properties: associativity, commutativity, idempotency, identity element
- Deduplicating, merging, capping, and numeric aggregation reducers
- Handling `None` / empty / initial values safely
- Bypassing reducers cleanly with `Overwrite(value)`

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive notes on reducer contracts, algebraic safety, patterns, Mermaid diagrams, and interview Q&As |
| [code/01_custom_reducers.py](./code/01_custom_reducers.py) | Runnable offline demo featuring dedup list, deep dict merge, bounded log, monotonic score, and `Overwrite` reset |
| [references.md](./references.md) | Curated official docs and LangGraph `>=1.0.0` vs. deprecated reducer patterns |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) to learn why associativity and immutability are mandatory for parallel fan-out.
2. Run the offline example:
   ```bash
   python code/01_custom_reducers.py
   ```
3. Notice how parallel branches update every reducer key simultaneously with zero `InvalidUpdateError` conflicts.
4. Review [references.md](./references.md) for current `Overwrite` guidance.

## Expected Outcomes

After completing this topic, you can design conflict-free, deterministic state merge semantics for complex parallel and cyclic LangGraph workflows.

## Official Documentation

- [Use Graph API — Reducers](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
