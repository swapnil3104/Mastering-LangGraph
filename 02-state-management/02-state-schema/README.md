# 02 — State Schema

Compare `TypedDict` (lightweight static typing), Python `@dataclass` (clean defaults and attribute access), and Pydantic `BaseModel` (runtime validation, coercion, and field constraints) for defining LangGraph state schemas.

## Topic Overview

LangGraph supports three first-class schema styles when initializing `StateGraph`. Picking the right one balances **runtime safety**, **developer ergonomics**, and **serialization overhead**. This lesson explores how each schema behaves at graph input, inside nodes, across super-steps, and at graph output.

## Learning Objectives

By the end of this lesson, you will be able to:

- Define `TypedDict` schemas using `total=False` and `NotRequired[T]` for optional fields.
- Define Python `@dataclass` schemas safely using `field(default_factory=...)` to avoid mutable-default bugs.
- Define Pydantic v2 `BaseModel` schemas with `Field(...)` constraints and `@field_validator` rules.
- Choose the optimal schema style based on validation boundaries, nesting depth, and performance requirements.

## Prerequisites

- [01 — Understanding State](../01-understanding-state/README.md).
- Familiarity with Python type hints, `dataclasses`, and Pydantic v2 basics.

## Concepts Covered

- Static typing vs runtime validation
- `TypedDict` (`total=True` / `total=False`, `Required`, `NotRequired`)
- `@dataclass` defaults & mutable default trap
- Pydantic `BaseModel` validation, coercion, and serialization caveats
- Schema coercion inside LangGraph (`state["key"]` vs `state.key`)

## Lesson Contents

| File | Description |
| :--- | :--- |
| [README.md](./README.md) | Lesson overview, objectives, run commands, and navigation |
| [notes.md](./notes.md) | Detailed comparison & 19-section guide covering `TypedDict`, `dataclass`, and Pydantic |
| [code/01_typeddict_state.py](./code/01_typeddict_state.py) | `TypedDict` schema with `NotRequired[str]` optional key |
| [code/02_pydantic_state.py](./code/02_pydantic_state.py) | Pydantic `BaseModel` schema with `Field` validation & error handling |
| [references.md](./references.md) | Curated official docs and current (`>=1.0.0`) vs deprecated API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) focusing on the comparison matrix and coercion internals.
2. Run [code/01_typeddict_state.py](./code/01_typeddict_state.py) and inspect the minimal dict-based syntax.
3. Run [code/02_pydantic_state.py](./code/02_pydantic_state.py) to observe runtime `ValidationError` enforcement.
5. Move on to [03 — State Updates](../03-state-updates/README.md).

## Running the Code

```bash
python 02-state-management/02-state-schema/code/01_typeddict_state.py
python 02-state-management/02-state-schema/code/02_pydantic_state.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Add `NotRequired[list[str]]` `tags` to `ProfileState` and safely default missing keys inside `greet_user`.
- **Intermediate:** Add a Pydantic `@field_validator` in `02_pydantic_state.py` to strip whitespace and reject blank subjects.
- **Advanced:** Build a hybrid boundary pattern combining a Pydantic `input_schema` (strict entry validation) with a fast `TypedDict` internal `OverallState` (zero per-step overhead).

**Outcome:** You will know exactly when to use `TypedDict`, `dataclass`, Pydantic `BaseModel`, or a hybrid combination in production systems.

## Navigation

- **Previous Lesson:** [01 — Understanding State](../01-understanding-state/README.md)
- **Next Lesson:** [03 — State Updates](../03-state-updates/README.md)

## Official Documentation

- [LangGraph Schemas (`TypedDict` / `dataclass` / Pydantic)](https://docs.langchain.com/oss/python/langgraph/graph-api#schema)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Pydantic v2 Documentation](https://docs.pydantic.dev/latest/)
