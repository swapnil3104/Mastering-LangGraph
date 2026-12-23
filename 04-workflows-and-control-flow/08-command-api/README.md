# 08 — Command API

> Part of [04 — Workflows & Control Flow](../README.md).

## Overview

Traditional `StateGraph` control flow separates **state updates** (inside nodes) from **navigation** (inside `add_conditional_edges`). The **`Command` API** (`from langgraph.types import Command`) unifies both into a single atomic return value: `Command(update={...}, goto="next_node")`. This is especially powerful for **agent handoffs**, **self-routing nodes**, **retry-with-counter loops**, and **jumping out of subgraphs to a parent node (`graph=Command.PARENT`)**.

## Learning Objectives

- Return `Command(update=..., goto=...)` to atomically mutate state and select the next node(s).
- Annotate node return types with `Command[Literal[...]]` so LangGraph renders outgoing edges accurately in Mermaid diagrams.
- Trigger parallel fan-out dynamically by passing a list of node names (`goto=["node_a", "node_b"]`) or `Send` objects.
- Jump from a child subgraph directly to a parent graph node using `graph=Command.PARENT`.
- Choose cleanly between `add_conditional_edges` and `Command` based on readability, coupling, and reuse.

## Prerequisites

- [02 — Conditional Workflows](../02-conditional-workflows/README.md), [06 — Loops and Cycles](../06-loops-and-cycles/README.md), and [07 — Subgraphs](../07-subgraphs/README.md).
- Familiarity with `typing.Literal`.
- `langgraph>=1.0.0` installed locally to execute the runnable script.

## Concepts Covered

- `Command(update=..., goto=..., graph=..., resume=...)` overview
- Atomic state update + navigation inside a single node
- `Command[Literal["node_a", "node_b", END]]` static edge hints
- Multi-target `goto=[...]` for parallel jumps
- Cross-boundary handoffs with `Command.PARENT`
- Trade-offs vs `add_conditional_edges`

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide covering `Command`, `Command[Literal[...]]`, `Command.PARENT`, Mermaid diagrams, pitfalls, and interview Q&A |
| [code/01_command_api.py](./code/01_command_api.py) | Runnable offline zero-API-key example: dynamic triage & handoff workflow using `Command(update=..., goto=...)` plus a child subgraph escalating via `Command.PARENT` |
| [references.md](./references.md) | Curated official LangGraph docs, API references, and v1.0 API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) focusing on when to pick `Command` over `add_conditional_edges` and why `Command[Literal[...]]` matters.
2. Run [code/01_command_api.py](./code/01_command_api.py) and trace both direct handoffs and the `Command.PARENT` escalation from the child subgraph.
4. Proceed to [09 — Send API and Map-Reduce](../09-send-api-and-map-reduce/README.md).

## Running the Example

```bash
python code/01_command_api.py
```

Or from the repository root:

```bash
python 04-workflows-and-control-flow/08-command-api/code/01_command_api.py
```

## Exercises Overview & Expected Outcomes

Exercises progress from refactoring a conditional edge graph to `Command` (Beginner), to building a peer-to-peer multi-specialist handoff loop with bounded hop counts (Intermediate), to creating a multi-subgraph escalation pipeline using `Command.PARENT` and verifying accurate `Literal` annotations (Advanced).

## Official Documentation Links

- [LangGraph Graph API — Use Guide (`Command`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Graph API — Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Using Subgraphs (`Command.PARENT`)](https://docs.langchain.com/oss/python/langgraph/use-subgraphs)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
