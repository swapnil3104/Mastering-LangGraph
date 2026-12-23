# 02 — State Management

> **Status:** Complete — All 6 lessons, conceptual notes, runnable code examples (`langgraph>=1.0.0`), exercises, and curated references are ready.

Deep dive into **designing clean, minimal, scalable state schemas**, mastering **partial state updates and reducers**, managing chat histories safely with **`MessagesState`**, **`add_messages`**, and **`RemoveMessage`**, and encapsulating internal workflows with **multiple state schemas** (`input_schema`, `output_schema`, and private node schemas).

---

## Overview

In LangGraph, **state** is the shared, typed data snapshot that flows through every node and edge across discrete **super-steps**. Every key in your state schema maps internally to an independent **channel** (such as `LastValue` for default overwrites or `BinaryOperatorAggregate` for reducers). Mastering state management prevents subtle parallel-write bugs (`InvalidUpdateError`), controls token and checkpoint growth, enforces clean public API contracts, and makes multi-agent workflows deterministic, inspectable, and replayable.

## Learning Objectives

By completing this module, you will be able to:

1. Explain how LangGraph represents state as a per-key collection of channels updated across super-steps.
2. Choose confidently among `TypedDict`, `dataclass`, and Pydantic `BaseModel` schemas based on validation, default-value, and performance trade-offs.
3. Write safe, minimal **partial state updates** that preserve sibling keys and keep checkpoints and stream deltas compact.
4. Design pure, deterministic **reducers** with `typing.Annotated` (built-in `operator.add` and custom conflict-resolution functions) for parallel fan-out/fan-in workflows.
5. Manage conversational histories cleanly using `MessagesState`, `add_messages` ID-based upserts, and `RemoveMessage` deletions.
6. Separate public graph contracts from internal working state using `input_schema`, `output_schema`, and private intermediate schemas.

## Prerequisites

- Completion of [01 — LangGraph Fundamentals](../01-langgraph-fundamentals/README.md) (understanding `StateGraph`, nodes, edges, `START`/`END`, `.compile()`, and `.invoke()`).
- Python 3.10+ typing familiarity (`TypedDict`, `NotRequired`, `Annotated`, `dataclass`, and basic Pydantic v2 models).
- A Python environment with `langgraph>=1.0.0`, `langchain-core`, and `pydantic>=2` installed to execute the scripts locally.

---

## State Merge Architecture

```mermaid
flowchart LR
    IN["Input Dict (input_schema)"] --> ST["Current State s_t"]
    ST --> N1["Node A (partial delta_A)"]
    ST --> N2["Node B (partial delta_B)"]
    N1 --> CH["Channel Layer"]
    N2 --> CH
    CH -->|"Unannotated key"| LV["LastValue (overwrite / conflict check)"]
    CH -->|"Annotated[T, reducer]"| RED["BinaryOperatorAggregate (reducer fold)"]
    CH -->|"add_messages"| MSG["ID-based Upsert & RemoveMessage"]
    LV & RED & MSG --> ST1["Next State s_{t+1}"]
    ST1 --> OUT["Public Output (output_schema)"]
```

### Key Formula: Reducer Fold

For any state key $k$ attached to a reducer $r_k$, LangGraph folds all updates $u_1, u_2, \dots, u_m$ produced during a super-step into the next state:

$$
s_{t+1}[k] = r_k\big(\dots r_k(s_t[k], u_1), \dots, u_m\big)
$$

---

## Module Navigation

| # | Subtopic Folder | Focus | Key Code Examples |
| :---: | :--- | :--- | :--- |
| 1 | [01-understanding-state/](./01-understanding-state/README.md) | Shared state snapshots, super-steps, channels, and serializable design | `01_basic_state.py` |
| 2 | [02-state-schema/](./02-state-schema/README.md) | Comparing `TypedDict`, `dataclass`, and Pydantic `BaseModel` schemas | `01_typeddict_state.py`, `02_pydantic_state.py` |
| 3 | [03-state-updates/](./03-state-updates/README.md) | Default overwrite semantics, partial dictionary updates, and key ownership | `01_state_update.py`, `02_partial_state_update.py` |
| 4 | [04-reducers/](./04-reducers/README.md) | `Annotated` reducers, `operator.add`, custom pure/commutative merges | `01_add_reducer.py`, `02_custom_reducer.py` |
| 5 | [05-messages-state/](./05-messages-state/README.md) | Built-in `MessagesState`, `add_messages` upserts, and `RemoveMessage` | `01_messages_state.py`, `02_add_messages.py` |
| 6 | [06-multiple-state-schemas/](./06-multiple-state-schemas/README.md) | Public `input_schema`/`output_schema` vs internal working & private schemas | `01_input_output_schema.py` |

## Recommended Learning Sequence

1. **[01 — Understanding State](./01-understanding-state/README.md):** Build mental clarity on shared state flow and channel lifecycles before adding complexity.
2. **[02 — State Schema](./02-state-schema/README.md):** Pick the right schema container (`TypedDict`, `dataclass`, or Pydantic `BaseModel`) for your contract and validation needs.
3. **[03 — State Updates](./03-state-updates/README.md):** Practice returning minimal partial deltas and understand why key ownership matters.
4. **[04 — Reducers](./04-reducers/README.md):** Unlock safe parallel fan-out/fan-in writes with `operator.add` and custom conflict-resolution reducers.
5. **[05 — MessagesState](./05-messages-state/README.md):** Apply specialized reducer semantics to real LLM conversation histories and message pruning.
6. **[06 — Multiple State Schemas](./06-multiple-state-schemas/README.md):** Hide scratchpad fields and expose crisp public contracts ready for production APIs and subgraphs.

---

## Exercises & Expected Outcomes

Every subtopic includes a tiered `exercises/README.md` with **Beginner**, **Intermediate**, and **Advanced** challenges:

- **01 — Understanding State:** Extend `OrderState`, add input validation nodes, and build a multi-step checkout pipeline with clean serializable state.
- **02 — State Schema:** Work with `NotRequired`/`total=False`, Pydantic `@field_validator`, and `dataclass` default factories.
- **03 — State Updates:** Inspect node deltas with `stream_mode="updates"`, eliminate full-state overwrites, and diagnose parallel `InvalidUpdateError` collisions.
- **04 — Reducers:** Implement dict-merge reducers with deletion semantics, numeric aggregators, and idempotent deduplicating reducers for fan-out pipelines.
- **05 — MessagesState:** Persist multi-turn conversations with `InMemorySaver`, implement sliding-window pruning with `RemoveMessage`, and handle message updates by ID.
- **06 — Multiple State Schemas:** Control public output exposure, introduce private inter-node schemas, and enforce multi-boundary contracts across subgraphs.

**Overall Outcome:** After completing these exercises, you will be able to architect production-grade LangGraph state layers that are type-safe, concurrency-safe, memory-bounded, and cleanly encapsulated.

---

## Navigation

- **Previous Module:** [01 — LangGraph Fundamentals](../01-langgraph-fundamentals/README.md)
- **Next Module:** [03 — Graph Construction](../03-graph-construction/README.md)

## Official Documentation & References

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Graph API — State, Schemas, & Reducers](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Persistence & Checkpointing](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Add Memory](https://docs.langchain.com/oss/python/langgraph/add-memory)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
