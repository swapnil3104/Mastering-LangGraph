# 04 — Entry and End Points

Use `START` and `END` sentinels (and compare them with legacy `set_entry_point` / `set_finish_point` helpers) to define explicit, flexible graph boundaries.

## Overview

Every executable workflow must answer two structural questions: *where does execution begin?* and *where can execution stop?* LangGraph answers both with two special virtual sentinel nodes—`START` and `END`—imported from `langgraph.graph`. Using explicit `START` and `END` edges works uniformly across linear pipelines, parallel startup branches, conditional entry routing, and multi-path early termination.

## Learning Objectives

- Import and wire `START` and `END` sentinels explicitly using `add_edge` and `add_conditional_edges`.
- Implement **parallel entry points** (multiple nodes launched simultaneously from `START`).
- Implement **conditional entry routing** from `START` to skip unnecessary preprocessing.
- Design **multi-path early termination** routing rejected or cached requests straight to `END`.
- Explain why `START`/`END` edges are preferred over legacy `set_entry_point` / `set_finish_point`.

## Prerequisites

- Completion of [01-graph-architecture](../01-graph-architecture/README.md), [02-nodes](../02-nodes/README.md), and [03-edges](../03-edges/README.md).
- Familiarity with `typing.Literal` for typed routing functions.
- `langgraph>=1.0.0` installed to execute scripts locally.

## Concepts Covered

- Virtual sentinels `START` (`"__start__"`) and `END` (`"__end__"`)
- Single, parallel, and conditional entry points
- Multiple terminal exits and implicit dead-end termination
- Short-circuiting with `Command(goto=END)`
- Legacy `set_entry_point` / `set_finish_point` aliases vs. modern `START` / `END`

## Contents

| File | Description |
| :--- | :--- |
| [README.md](./README.md) | Lesson overview, learning path, and run instructions |
| [notes.md](./notes.md) | Comprehensive 19-section guide to `START` and `END` sentinels |
| [code/01_entry_end_points.py](./code/01_entry_end_points.py) | Authorization gate using `START`, conditional routing, and dual `END` paths |
| [references.md](./references.md) | Official docs and current (`>=1.0.0`) vs. deprecated APIs |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) to understand how `START` and `END` work internally as Pregel channels.
2. Study and run [code/01_entry_end_points.py](./code/01_entry_end_points.py).

## Run Commands

```bash
# Run the START/END authorization routing example
python 01-langgraph-fundamentals/04-entry-and-end-points/code/01_entry_end_points.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Convert `01_entry_end_points.py` to route conditionally directly from `START` using `add_conditional_edges(START, ...)`.
- **Intermediate:** Add a second parallel entry node starting from `START` that logs incoming usernames using a list reducer.
- **Advanced:** Build a multi-gate request validation pipeline (auth → rate-limit → serve) where any failed gate terminates early at `END` with an appropriate HTTP-style status code.

## Official Documentation

- [START and END Nodes](https://docs.langchain.com/oss/python/langgraph/graph-api#start-node)
- [Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
