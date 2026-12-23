# 05 — Branching and Merging

> Part of [04 — Workflows & Control Flow](../README.md).

## Overview

Real workflows combine **conditional routing** and **parallel fan-out** into asymmetric graphs: some inputs take a single fast path, others fan out into multiple branches of **different depths** (1 step vs 2 steps), and everything must reconverge cleanly at a merge node. **Branching and merging** teaches you how LangGraph schedules multi-predecessor joins, handles uneven branch lengths, and uses `defer=True` (v1.0) so a merge node waits reliably for all active upstream paths without firing prematurely.

## Learning Objectives

- Distinguish symmetric diamond joins from asymmetric / uneven-depth branch topologies.
- Use multi-predecessor fan-in (`add_edge(["a", "b"], "merge")`) vs independent single edges (`add_edge("a", "merge")`, `add_edge("b", "merge")`).
- Understand **when** a merge node executes early (once per incoming edge) vs waits for all branches to finish.
- Use `defer=True` on `add_node(...)` to defer merge execution until all pending upstream branches—including conditional or multi-hop ones—have completed.
- Design clean optional-branch pipelines (e.g., always run fast checks, conditionally run deep check, always merge once).

## Prerequisites

- [02 — Conditional Workflows](../02-conditional-workflows/README.md) and [04 — Parallel Execution](../04-parallel-execution/README.md).
- Clear understanding of Pregel supersteps and reducers (`operator.add`, custom dict reducers).
- `langgraph>=1.0.0` installed locally to execute the runnable script.

## Concepts Covered

- Diamond topologies (`A -> B, C -> D`)
- Uneven branch lengths (`A -> B -> B2 -> D` alongside `A -> C -> D`)
- Eager join vs synchronized join (`add_edge([u1, u2], merge)`)
- Deferred merge nodes (`add_node("merge", fn, defer=True)`)
- Conditional multi-branch fan-out (returning a list of nodes from a router)
- Reconciling partial/optional branch outputs in a single synthesizer

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide covering diamond merges, uneven depths, `defer=True`, Mermaid diagrams, pitfalls, and interview Q&A |
| [code/01_branching_and_merging.py](./code/01_branching_and_merging.py) | Runnable offline zero-API-key example: conditional multi-branch order processor with uneven branch depths and `defer=True` merge |
| [references.md](./references.md) | Curated official LangGraph docs, API references, and v1.0 API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) focusing on **How It Works Internally** (especially the difference between eager single edges, list fan-in edges, and `defer=True`).
2. Run [code/01_branching_and_merging.py](./code/01_branching_and_merging.py) and observe how the `merge_results` node executes **exactly once** regardless of whether 1, 2, or 3 branches (with different hop counts) were activated.
4. Continue to [06 — Loops and Cycles](../06-loops-and-cycles/README.md).

## Running the Example

```bash
python code/01_branching_and_merging.py
```

Or from the repository root:

```bash
python 04-workflows-and-control-flow/05-branching-and-merging/code/01_branching_and_merging.py
```

## Exercises Overview & Expected Outcomes

Exercises walk through comparing eager vs deferred merges on uneven depths (Beginner), building a conditional 2-of-3 fan-out with a synchronized merge (Intermediate), and constructing an asymmetric compliance graph with nested optional verification hops and deterministic audit counts (Advanced).

## Official Documentation Links

- [LangGraph Graph API — Use Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Graph API — Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Workflows and Agents Guide](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
