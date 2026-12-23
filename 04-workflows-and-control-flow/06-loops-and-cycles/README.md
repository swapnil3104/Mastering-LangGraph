# 06 — Loops and Cycles

> Part of [04 — Workflows & Control Flow](../README.md).

## Overview

Unlike pure DAG orchestrators, LangGraph natively supports **cycles**—edges that route execution back to an earlier node so a workflow can retry, refine, self-correct, or loop through tool calls until a goal is achieved. With that power comes responsibility: every cycle must have a **deterministic stopping condition**, an explicit **iteration counter**, and a configured **`recursion_limit`** safeguard to handle `GraphRecursionError` gracefully.

## Learning Objectives

- Build bounded generate → evaluate → refine cycles using `add_conditional_edges`.
- Track iteration counters and feedback history cleanly in state without infinite loops.
- Configure `config={"recursion_limit": N}` and catch `GraphRecursionError` safely as a defense-in-depth guardrail.
- Understand how Pregel supersteps count toward `recursion_limit` (default `25`).
- Distinguish graceful "max-attempts reached" exits (preferred) from hard `GraphRecursionError` aborts.

## Prerequisites

- [02 — Conditional Workflows](../02-conditional-workflows/README.md) (`add_conditional_edges`, `path_map`).
- Familiarity with `Annotated[list[...], operator.add]` for accumulating feedback history.
- `langgraph>=1.0.0` installed locally to execute the runnable script.

## Concepts Covered

- Directed cyclic graphs (DCGs) in LangGraph
- Bounded retry / refinement loops
- Dual stopping conditions: *quality threshold met* OR *`attempts >= max_attempts`*
- `recursion_limit` in `RunnableConfig` and `GraphRecursionError`
- Feedback injection across loop iterations
- Convergence detection (detecting stalled/no-progress loops)

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide covering cycle mechanics, `recursion_limit`, `GraphRecursionError`, Mermaid diagrams, pitfalls, and interview Q&A |
| [code/01_loops_and_cycles.py](./code/01_loops_and_cycles.py) | Runnable offline zero-API-key example: draft → evaluate → refine cycle with max-attempts exit, feedback history, and `GraphRecursionError` demo |
| [references.md](./references.md) | Curated official LangGraph docs, API references, and v1.0 API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) paying special attention to dual stopping conditions and `recursion_limit` math.
2. Run [code/01_loops_and_cycles.py](./code/01_loops_and_cycles.py) to observe a passing refinement loop, a graceful max-attempts exit, and a caught `GraphRecursionError`.
4. Move on to [07 — Subgraphs](../07-subgraphs/README.md).

## Running the Example

```bash
python code/01_loops_and_cycles.py
```

Or from the repository root:

```bash
python 04-workflows-and-control-flow/06-loops-and-cycles/code/01_loops_and_cycles.py
```

## Exercises Overview & Expected Outcomes

Exercises guide you from adding a plateau/no-progress detector (Beginner), to building a tool-style retry loop with exponential backoff metadata (Intermediate), to implementing a best-so-far checkpointed refinement loop that always returns the highest-scoring draft even if later edits regress (Advanced).

## Official Documentation Links

- [LangGraph Graph API — Use Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Graph API — Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Workflows and Agents Guide — Evaluator-Optimizer](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
