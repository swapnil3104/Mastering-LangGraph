# 07 — Subgraphs

> Part of [04 — Workflows & Control Flow](../README.md).

## Overview

As agentic applications grow beyond a handful of nodes, putting everything into a single flat `StateGraph` becomes difficult to read, test, and reuse across teams. **Subgraphs** let you compile self-contained graphs and embed them inside a parent graph—either sharing the **same state schema** (added directly as a node) or maintaining an **isolated private schema** (invoked inside a wrapper node that maps inputs and outputs).

## Learning Objectives

- Compose nested workflows using **shared-state subgraphs** (`parent.add_node("sub", child_graph)`).
- Encapsulate private child state using **transformed-state subgraphs** (wrapper node calling `child.invoke(...)`).
- Navigate from a child subgraph back into a parent node using `Command(goto=..., update=..., graph=Command.PARENT)`.
- Stream events from nested subgraphs using `stream(..., subgraphs=True)`.
- Decide when to modularize a group of nodes into a subgraph vs keeping them flat.

## Prerequisites

- [01 — Sequential Workflows](../01-sequential-workflows/README.md) through [06 — Loops and Cycles](../06-loops-and-cycles/README.md).
- Clear understanding of `TypedDict` schemas and reducers.
- `langgraph>=1.0.0` installed locally to execute the runnable script.

## Concepts Covered

- Shared-state subgraph composition (`add_node("name", compiled_subgraph)`)
- Different/private-state subgraph composition (input/output adapter node)
- Multi-level nesting and namespace isolation
- Checkpointer inheritance vs independent subgraph persistence
- Cross-boundary parent jumps via `Command.PARENT`
- Hierarchical streaming (`subgraphs=True`)

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide covering shared vs isolated subgraphs, `Command.PARENT`, Mermaid diagrams, pitfalls, and interview Q&A |
| [code/01_subgraphs.py](./code/01_subgraphs.py) | Runnable offline zero-API-key example combining a **shared-state** subgraph and a **private/transformed-state** subgraph inside one parent orchestrator |
| [references.md](./references.md) | Curated official LangGraph docs, API references, and v1.0 API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) to compare shared-state vs transformed-state subgraphs and understand `Command.PARENT`.
2. Run [code/01_subgraphs.py](./code/01_subgraphs.py) and observe both nested state isolation and `stream(subgraphs=True)`.
4. Proceed to [08 — Command API](../08-command-api/README.md).

## Running the Example

```bash
python code/01_subgraphs.py
```

Or from the repository root:

```bash
python 04-workflows-and-control-flow/07-subgraphs/code/01_subgraphs.py
```

## Exercises Overview & Expected Outcomes

Exercises progress from building a reusable shared-state subgraph invoked in two places (Beginner), to wrapping a private-schema subgraph with strict field translation and isolation assertions (Intermediate), to building a multi-team parent graph where a child subgraph escalates back to the parent using `Command.PARENT` (Advanced).

## Official Documentation Links

- [Using Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs)
- [LangGraph Graph API — Use Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Graph API — Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
