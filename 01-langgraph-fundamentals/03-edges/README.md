# 03 — Edges

Connect nodes with static sequential edges, concurrent fan-out branches, and synchronized fan-in joins to define execution flow cleanly.

## Overview

Edges turn isolated Python functions into an orchestrated workflow. Beyond simple `A -> B` pipelines, LangGraph's edge model gives you **parallel fan-out**, **barrier-synchronized fan-in**, and a bridge to **dynamic conditional routing** (`add_conditional_edges` and `Command`). This lesson focuses on how static, fan-out, and fan-in edges compile to internal Pregel trigger channels and how reducers keep parallel writes conflict-free.

## Learning Objectives

- Wire sequential pipelines using `builder.add_edge(source, target)`.
- Trigger concurrent node execution in the same super-step via **fan-out** edges.
- Synchronize multiple upstream branches into a single downstream node via **fan-in** edges (`add_edge(["a", "b"], "merge")`).
- Explain why parallel writes to the same state key require a reducer (e.g., `operator.add`) to avoid `InvalidUpdateError`.
- Distinguish between static edges, fan-in waiting barriers, conditional edges, and `defer=True`.

## Prerequisites

- Completion of [01-graph-architecture](../01-graph-architecture/README.md) and [02-nodes](../02-nodes/README.md).
- Familiarity with `typing.Annotated` and `operator.add`.
- `langgraph>=1.0.0` installed to execute scripts locally.

## Concepts Covered

- Static (normal) edges and `EphemeralValue` triggers
- Fan-out concurrency within a single Pregel super-step
- Fan-in barrier joins (`NamedBarrierValue`)
- Asymmetric branch lengths and `defer=True`
- Preview of conditional edges vs. `Command` vs. `Send`

## Contents

| File | Description |
| :--- | :--- |
| [README.md](./README.md) | Lesson overview, learning path, and run instructions |
| [notes.md](./notes.md) | Comprehensive 19-section deep dive on LangGraph edges |
| [code/01_basic_edges.py](./code/01_basic_edges.py) | Sequential static edges accumulating a trace list |
| [code/02_multiple_edges.py](./code/02_multiple_edges.py) | Parallel fan-out and barrier fan-in using `operator.add` reducer |
| [references.md](./references.md) | Official docs and current (`>=1.0.0`) vs. deprecated APIs |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) to learn how static, fan-out, and fan-in edges map to Pregel trigger channels.
2. Study and run [code/01_basic_edges.py](./code/01_basic_edges.py).
3. Study and run [code/02_multiple_edges.py](./code/02_multiple_edges.py) and trace super-steps 1–4.

## Run Commands

```bash
# Sequential static edges
python 01-langgraph-fundamentals/03-edges/code/01_basic_edges.py

# Parallel fan-out and barrier fan-in
python 01-langgraph-fundamentals/03-edges/code/02_multiple_edges.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Add a third parallel branch (`search_faq`) and join all three branches into `merge`.
- **Intermediate:** Temporarily remove `operator.add` to observe `InvalidUpdateError`, then explain both reducer-based and distinct-key fixes.
- **Advanced:** Build a diamond graph with asymmetric branch depths and compare `add_edge(["a", "b"], "merge")` vs. `defer=True`.

## Official Documentation

- [LangGraph Edges](https://docs.langchain.com/oss/python/langgraph/graph-api#edges)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
