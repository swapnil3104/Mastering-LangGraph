# 01 — Graph Architecture

Understand how a LangGraph `StateGraph` models workflows as typed state channels, callable nodes, and directed edges executed by a Pregel-inspired Bulk Synchronous Parallel (BSP) runtime.

## Overview

Before writing complex agents, you need a rock-solid mental model of *what* a LangGraph graph actually is. Unlike plain Python scripts or strictly acyclic pipelines (DAGs), LangGraph separates **topology declaration** (`StateGraph` builder) from **deterministic super-step execution** (`CompiledStateGraph`). This lesson covers the formal graph model, the Pregel execution loop, schema boundaries, and topology visualization.

## Learning Objectives

- Define a LangGraph workflow formally as $G = (V, E, S, R)$ (vertices, edges, state channels, and reducers).
- Explain the three phases of a Pregel super-step: **Plan**, **Execute**, and **Update**.
- Distinguish between `StateGraph` (mutable builder) and `CompiledStateGraph` (immutable executable).
- Build and inspect a multi-node `StateGraph` using `draw_mermaid()` and `draw_ascii()`.
- Separate external I/O boundaries using `input_schema` and `output_schema`.

## Prerequisites

- Python 3.10+ with familiarity in `TypedDict` and type annotations.
- Conceptual familiarity with directed graphs (nodes and edges).
- `langgraph>=1.0.0` (and optional `grandalf` for ASCII rendering) to execute scripts locally.

## Concepts Covered

- Directed cyclic graphs vs. DAGs and chain pipelines
- `StateGraph` blueprint and channel derivation from schemas
- Pregel BSP super-steps, atomic snapshots, and channel versioning
- Graph compilation boundary and `DrawableGraph` introspection
- `input_schema`, `output_schema`, and `context_schema` separation

## Contents

| File | Description |
| :--- | :--- |
| [README.md](./README.md) | Lesson overview, learning path, and run instructions |
| [notes.md](./notes.md) | Comprehensive 19-section architectural deep dive |
| [code/01_simple_graph.py](./code/01_simple_graph.py) | 3-node sequential `StateGraph` demonstrating state flow across nodes |
| [code/02_graph_visualization.py](./code/02_graph_visualization.py) | Export compiled topology to Mermaid syntax and ASCII art |
| [diagrams/graph_architecture.mmd](./diagrams/graph_architecture.mmd) | Mermaid architecture diagram of `StateGraph` and the Pregel BSP loop |
| [references.md](./references.md) | Official docs and current (`>=1.0.0`) vs. deprecated APIs |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) to build the mental model of channels, reducers, and Pregel super-steps.
2. Inspect [diagrams/graph_architecture.mmd](./diagrams/graph_architecture.mmd) alongside Sections 5–6 of the notes.
3. Study and run [code/01_simple_graph.py](./code/01_simple_graph.py).
4. Study and run [code/02_graph_visualization.py](./code/02_graph_visualization.py) and compare its Mermaid output with `diagrams/graph_architecture.mmd`.

## Run Commands

```bash
# Run the 3-node pipeline example
python 01-langgraph-fundamentals/01-graph-architecture/code/01_simple_graph.py

# Export Mermaid and ASCII topology representations
python 01-langgraph-fundamentals/01-graph-architecture/code/02_graph_visualization.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Insert a fourth node (`to_upper`) into `01_simple_graph.py` and verify state updates propagate correctly.
- **Intermediate:** Export Mermaid from `02_graph_visualization.py` and explain every difference versus `diagrams/graph_architecture.mmd`.
- **Advanced:** Refactor `PipelineState` with dedicated `input_schema` and `output_schema`, and write a short trace table mapping each super-step's active nodes, read snapshot, and channel writes.

## Official Documentation

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Thinking in LangGraph](https://docs.langchain.com/oss/python/langgraph/thinking-in-langgraph)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
