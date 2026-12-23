# 04 — Workflows & Control Flow

> **Status:** Complete — All 10 subtopics include comprehensive notes, runnable offline Python examples (`langgraph>=1.0.0`), curated references, and tiered exercises.

Master how LangGraph orchestrates execution beyond simple straight-line chains. In this module you progress from deterministic **sequential pipelines** to **conditional branching**, **multi-way routing**, **parallel fan-out/fan-in**, **diamond merging**, **bounded cycles**, **composable subgraphs**, **unified `Command` control flow**, **dynamic map-reduce with `Send`**, and the **five classic agentic workflow design patterns**.

## Module Overview

In LangGraph, a workflow is a directed graph whose execution is governed by **Pregel-inspired supersteps**. Nodes read the current state, perform work (deterministic Python logic or LLM/tool calls), and emit partial state updates merged via **reducers**. Edges—static, conditional, parallel, cyclic, or dynamically returned via `Command`/`Send`—decide which nodes run in the next superstep.

This module builds every control-flow primitive from first principles using offline, zero-API-key Python examples so you can verify routing, merging, loop termination, and map-reduce invariants deterministically before plugging in LLMs in Module 05.

## Learning Objectives

By completing this module, you will be able to:

1. Construct linear multi-step workflows with `StateGraph`, `START`, `END`, and typed `TypedDict` state schemas.
2. Implement deterministic and heuristic branching with `add_conditional_edges`, `path_map`, and explicit `Literal` return annotations.
3. Build multi-way intent/task routers with safe fallback paths and structured classification contracts.
4. Execute independent branches concurrently within the same superstep and reconcile writes safely with state reducers (`operator.add` and custom reducers).
5. Model asymmetric branching and fan-in synchronization (diamond joins, multi-predecessor edges, and `defer=True` patterns).
6. Design safe iterative loops and cycles with explicit exit conditions, retry counters, and `recursion_limit` / `GraphRecursionError` handling.
7. Compose complex applications from reusable subgraphs with shared or transformed state schemas and parent communication via `Command.PARENT`.
8. Unify state updates and dynamic navigation inside a single node using `Command(update=..., goto=...)`.
9. Implement runtime-determined fan-out and map-reduce pipelines using `Send(node, payload)`.
10. Architect production systems using the five classic workflow blueprints: **Prompt Chaining**, **Routing**, **Parallelization**, **Orchestrator-Worker**, and **Evaluator-Optimizer**.

## Prerequisites

- **Module 01–02:** Basic understanding of LangGraph state graphs, nodes, edges, and Python `TypedDict` / `Annotated` typing.
- **Module 03:** Graph construction fundamentals ([03-graph-construction](../03-graph-construction/README.md))—compiling graphs, defining schemas, and inspecting execution flow.
- **Python 3.10+:** Familiarity with type annotations (`Literal`, `Annotated`, `TypedDict`), `operator.add`, dataclasses, and assertions.
- **Environment:** `pip install "langgraph>=1.0.0"` to execute the runnable scripts (all examples run fully offline with zero API keys).

## Module Roadmap

```mermaid
flowchart TD
    M03["03 — Graph Construction"] --> S01["01 Sequential Workflows"]
    S01 --> S02["02 Conditional Workflows"]
    S02 --> S03["03 Routing"]
    S01 --> S04["04 Parallel Execution"]
    S02 --> S05["05 Branching and Merging"]
    S04 --> S05
    S02 --> S06["06 Loops and Cycles"]
    S05 --> S07["07 Subgraphs"]
    S03 --> S08["08 Command API"]
    S06 --> S08
    S07 --> S08
    S04 --> S09["09 Send API and Map-Reduce"]
    S08 --> S09
    S05 --> S10["10 Workflow Design Patterns"]
    S06 --> S10
    S09 --> S10
    S10 --> M05["05 — LLM Integration"]
```

## Subtopic Navigation

| # | Subtopic | Focus | Code Example |
| :---: | :--- | :--- | :--- |
| 01 | [01-sequential-workflows](./01-sequential-workflows/README.md) | Linear pipelines, `START`/`END`, `add_sequence`, `input_schema`/`output_schema` | [01_sequential_workflows.py](./01-sequential-workflows/code/01_sequential_workflows.py) |
| 02 | [02-conditional-workflows](./02-conditional-workflows/README.md) | `add_conditional_edges`, deterministic predicates, `path_map`, guard branches | [01_conditional_workflows.py](./02-conditional-workflows/code/01_conditional_workflows.py) |
| 03 | [03-routing](./03-routing/README.md) | Multi-way dispatch, intent classification routers, confidence thresholds & fallbacks | [01_routing.py](./03-routing/code/01_routing.py) |
| 04 | [04-parallel-execution](./04-parallel-execution/README.md) | Static fan-out, same-superstep execution, `Annotated` reducers, conflict prevention | [01_parallel_execution.py](./04-parallel-execution/code/01_parallel_execution.py) |
| 05 | [05-branching-and-merging](./05-branching-and-merging/README.md) | Diamond topologies, multi-predecessor fan-in, uneven branch depths, `defer=True` | [01_branching_and_merging.py](./05-branching-and-merging/code/01_branching_and_merging.py) |
| 06 | [06-loops-and-cycles](./06-loops-and-cycles/README.md) | Bounded cycles, evaluator-refiner loops, retry counters, `GraphRecursionError` | [01_loops_and_cycles.py](./06-loops-and-cycles/code/01_loops_and_cycles.py) |
| 07 | [07-subgraphs](./07-subgraphs/README.md) | Nested compiled graphs, shared vs transformed state, `Command.PARENT`, modularity | [01_subgraphs.py](./07-subgraphs/code/01_subgraphs.py) |
| 08 | [08-command-api](./08-command-api/README.md) | Atomic state update + navigation via `Command(update=..., goto=...)` | [01_command_api.py](./08-command-api/code/01_command_api.py) |
| 09 | [09-send-api-and-map-reduce](./09-send-api-and-map-reduce/README.md) | Dynamic runtime fan-out with `Send`, private worker state, reducer aggregation | [01_send_api_and_map_reduce.py](./09-send-api-and-map-reduce/code/01_send_api_and_map_reduce.py) |
| 10 | [10-workflow-design-patterns](./10-workflow-design-patterns/README.md) | Prompt Chaining, Routing, Parallelization, Orchestrator-Worker, Evaluator-Optimizer | [01_workflow_design_patterns.py](./10-workflow-design-patterns/code/01_workflow_design_patterns.py) |

## Recommended Learning Sequence

1. **Foundations (Linear & Branching):** Complete `01-sequential-workflows` → `02-conditional-workflows` → `03-routing` to master deterministic graph execution and multi-way branching.
2. **Concurrency & Joins:** Study `04-parallel-execution` → `05-branching-and-merging` to understand Pregel supersteps, reducers, and synchronizing diamond/asymmetric graphs.
3. **Iteration & Composition:** Work through `06-loops-and-cycles` → `07-subgraphs` to safely introduce cycles and break complex graphs into reusable modules.
4. **Dynamic Control Flow:** Master `08-command-api` → `09-send-api-and-map-reduce` for node-driven jumps, subgraph-to-parent handoffs, and variable-length parallel map-reduce.
5. **Synthesis:** Finish with `10-workflow-design-patterns`, combining all primitives into the five canonical production workflow architectures.

## Outcomes

After working through the notes, runnable scripts, and exercises in this module, you will have:

- Ten tested, offline reference scripts demonstrating every core LangGraph v1.0 control-flow API.
- Clear mental models for superstep scheduling, reducer semantics, cycle termination, subgraph isolation, and dynamic fan-out.
- Ready-to-adapt templates for production routing, validation loops, orchestrator-worker systems, and map-reduce pipelines.

## Official Documentation & References

- [LangGraph Graph API — Use Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Graph API — Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Workflows and Agents Guide](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [Using Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

---

[Previous: 03-graph-construction](../03-graph-construction/README.md) • [Next: 05-llm-integration](../05-llm-integration/README.md)
