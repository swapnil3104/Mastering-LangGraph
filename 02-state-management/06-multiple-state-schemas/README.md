# 06 — Multiple State Schemas

Separate public `input_schema` and `output_schema` contracts from internal working state and private inter-node schemas to keep LangGraph applications clean, minimal, and encapsulated.

## Topic Overview

Production graphs frequently need internal scratchpad fields—retrieved raw chunks, confidence scores, retry counters, debug traces—that callers should neither supply nor receive. In LangGraph `>=1.0.0`, `StateGraph(OverallState, input_schema=InputState, output_schema=OutputState)` cleanly filters inputs and outputs while allowing nodes to communicate through private intermediate schemas.

## Learning Objectives

By the end of this lesson, you will be able to:

- Define separate `InputState`, `OutputState`, and `OverallState` schemas.
- Configure `StateGraph` using current `>=1.0.0` keyword arguments (`input_schema`, `output_schema`).
- Design private intermediate node schemas so nodes only read and expose what they need.
- Prevent internal scratchpad fields and debug notes from leaking out of `.invoke()` or API responses.

## Prerequisites

- [02 — State Schema](../02-state-schema/README.md) (`TypedDict`, `dataclass`, Pydantic).
- [03 — State Updates](../03-state-updates/README.md) (partial updates and channel filtering).

## Concepts Covered

- Public API boundary encapsulation (`input_schema` vs `output_schema`)
- `OverallState` as the union of all internal channels
- Schema coercion and key filtering at graph entry and exit
- Private intermediate schemas between specific nodes
- Current (`>=1.0.0`) `input_schema`/`output_schema` vs deprecated `input`/`output` kwargs

## Lesson Contents

| File | Description |
| :--- | :--- |
| [README.md](./README.md) | Lesson overview, objectives, run commands, and navigation |
| [notes.md](./notes.md) | Comprehensive 19-section guide to multiple & private state schemas |
| [code/01_input_output_schema.py](./code/01_input_output_schema.py) | Graph separating `InputState`, `OutputState`, and `OverallState` |
| [references.md](./references.md) | Curated official docs and current (`>=1.0.0`) vs deprecated API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) focusing on how channel filtering works at graph entry and exit.
2. Run [code/01_input_output_schema.py](./code/01_input_output_schema.py) and observe how `internal_notes` and `confidence` are filtered out.
4. Review [02 — State Management](../README.md) before advancing to [03 — Graph Construction](../../03-graph-construction/README.md).

## Running the Code

```bash
python 02-state-management/06-multiple-state-schemas/code/01_input_output_schema.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Expose `confidence` inside `OutputState` while keeping `internal_notes` private.
- **Intermediate:** Introduce a private `ReasoningState` schema passed solely between `think` and `respond`.
- **Advanced:** Combine a Pydantic `input_schema`, a `TypedDict` `OverallState` with reducers, a private `AuditState` channel, and a clean public `OutputState`.

**Outcome:** You will build cleanly encapsulated graphs and subgraphs whose public interfaces never leak internal implementation details.

## Navigation

- **Previous Lesson:** [05 — MessagesState](../05-messages-state/README.md)
- **Next Module:** [03 — Graph Construction](../../03-graph-construction/README.md)

## Official Documentation

- [Input/Output & Private Schemas](https://docs.langchain.com/oss/python/langgraph/graph-api#define-input-and-output-schemas)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
