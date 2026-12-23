# 02 — Conditional Workflows

> Part of [04 — Workflows & Control Flow](../README.md).

## Overview

Real-world workflows rarely execute the exact same sequence of steps for every input. **Conditional workflows** inspect the current state after a node completes and dynamically choose the next node (or `END`) using `add_conditional_edges`. This enables validation gates, risk-tier handling, early exits, feature flags, and fallback branches while keeping every node focused and testable.

## Learning Objectives

- Define pure, deterministic routing functions returning typed `Literal[...]` labels.
- Wire conditional branches cleanly with `add_conditional_edges(source, router_fn, path_map)`.
- Use `path_map` to decouple logical decision labels from concrete node names and improve graph visualization.
- Implement guard gates and early-exit branches targeting `END` directly.
- Avoid common conditional pitfalls such as missing fallback branches, side effects inside routers, or unhandled return keys.

## Prerequisites

- [01 — Sequential Workflows](../01-sequential-workflows/README.md) (`StateGraph`, `START`, `END`, partial state updates).
- Python `typing.Literal` and basic boolean/threshold branching logic.
- `langgraph>=1.0.0` installed locally to execute the runnable script.

## Concepts Covered

- Conditional edges and decision functions
- `path_map` mapping vs direct node-name returns
- Conditional entry points (`add_conditional_edges(START, ...)`)
- Guard clauses and early termination (`END`)
- Separating *state mutation* (nodes) from *navigation decisions* (routers)
- Multi-branch convergence back to a shared terminal node

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide with Mermaid diagrams, API reference, examples, pitfalls, and interview Q&A |
| [code/01_conditional_workflows.py](./code/01_conditional_workflows.py) | Runnable offline zero-API-key example: loan/expense approval workflow with validation gate, `path_map`, and risk-tier branching |
| [references.md](./references.md) | Curated official LangGraph docs, API references, and v1.0 API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) to understand how conditional edges work inside Pregel supersteps and why `path_map` matters.
2. Run and inspect [code/01_conditional_workflows.py](./code/01_conditional_workflows.py) across all four test cases (invalid, auto-approve, manager review, reject).
4. Review [references.md](./references.md) and compare conditional edges with the `Command` API covered later in [08-command-api](../08-command-api/README.md).

## Running the Example

```bash
python code/01_conditional_workflows.py
```

Or from the repository root:

```bash
python 04-workflows-and-control-flow/02-conditional-workflows/code/01_conditional_workflows.py
```

## Exercises Overview & Expected Outcomes

Exercises progress from adding a new threshold branch with `path_map` (Beginner), to implementing a conditional entry point from `START` with early rejection (Intermediate), to building a multi-gate compliance screening workflow with deterministic decision traces (Advanced).

## Official Documentation Links

- [LangGraph Graph API — Use Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Graph API — Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Workflows and Agents Guide](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
