# 01 — StateGraph

Instantiate, configure, and compile `StateGraph` builders cleanly—using fluent method chaining for small pipelines, explicit multi-statement configuration for production workflows, and reusable factory functions for dynamic parameterization.

## 🎯 Learning Objectives

- Understand the builder pattern separating `StateGraph` (construction-time) from `CompiledStateGraph` (execution-time).
- Register state schemas (`state_schema`, `input_schema`, `output_schema`, `context_schema`), nodes (`add_node`), and edges (`add_edge`, `add_sequence`, `add_conditional_edges`).
- Choose between fluent method chaining and explicit statement-per-line builder code.
- Recognize the static validation checks executed by `.compile()` and fix common wiring errors.

## 📋 Prerequisites

- [Module 02 — State Management](../../02-state-management/README.md): `TypedDict` state schemas and reducers.
- Python 3.10+ type hints (`TypedDict`, `Annotated`, `Callable`).
- `langgraph>=1.0.0` installed locally to execute the script.

## 🧠 Concepts Covered

- `StateGraph` constructor parameters (`state_schema`, `context_schema`, `input_schema`, `output_schema`)
- `START` and `END` virtual sentinel nodes
- `add_node()` options: `retry_policy`, `cache_policy`, `defer`, `metadata`, `destinations`
- Fluent method chaining vs. explicit builder style vs. graph factories
- Compile-time validation and `CompiledStateGraph` immutability

## 📁 Folder Contents

| File | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Complete 19-section technical guide to `StateGraph`, internals, APIs, examples, and interview Q&As |
| [code/01_state_graph_builder.py](./code/01_state_graph_builder.py) | Fluent method-chaining example building and compiling a two-node arithmetic pipeline |
| [references.md](./references.md) | Curated official docs and current (`>=1.0.0`) vs. deprecated API notes |

## 🧭 Practical Learning Sequence

1. Read [notes.md](./notes.md) focusing on the builder lifecycle, `compile()` validation rules, and factory patterns.
2. Run `01_state_graph_builder.py` and trace how `{"value": 2}` transforms through `add_five` and `multiply_three`.
3. Complete the exercises in `exercises/` *(omitted in current layout)* to add nodes, build a configurable graph factory, and enforce input/output schemas.
4. Review [references.md](./references.md) to check `context_schema` and other LangGraph 1.0+ API conventions.

## ▶️ Run Commands

From the repository root:

```bash
python 03-graph-construction/01-state-graph/code/01_state_graph_builder.py
```

Or from inside `03-graph-construction/01-state-graph/`:

```bash
python code/01_state_graph_builder.py
```

## 🧪 Exercises Overview & Expected Outcomes

- **Beginner:** Extend the chained pipeline with a `subtract_one` node so input `2` produces `{'value': 20}`.
- **Intermediate:** Refactor construction into a configurable `make_math_graph(multiplier: int, offset: int = 5)` factory function.
- **Advanced:** Define separate `InputState`, `InternalState`, and `OutputState` schemas and wire a graph with `retry_policy` and explicit validation checks.

## 📖 Official Documentation

- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Graph API Overview](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [StateGraph API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart)

---

[← Module 03 README](../README.md) • [Next: 02 — Building Graphs →](../02-building-graphs/README.md)
