# Notes — State Schema

## 1. Introduction

Your state schema is the formal contract of a LangGraph application. It tells Python type checkers (`mypy`, `pyright`), LangGraph Studio, API consumers, and your teammates what fields exist, what types they hold, and which fields are optional or validated.

LangGraph natively supports three schema styles:
1. **`typing.TypedDict`** (default and fastest)
2. **`dataclasses.dataclass`** (clean attribute access and defaults)
3. **`pydantic.BaseModel`** (strict runtime validation and coercion)

---

## 2. What Is a State Schema?

A state schema defines the keys, types, optional defaults, and reducer annotations used by `StateGraph` to construct its internal channel registry. Each style represents the same underlying channel graph, differing primarily in how LangGraph constructs the `state` object passed into your node functions and whether runtime validation executes when state is initialized or updated.

---

## 3. Why It Is Important

- **Preventing Silent Data Bugs:** Invalid user input (e.g., negative priority, missing required fields) can poison downstream LLM calls if not validated early.
- **Developer Ergonomics:** `dataclass` and `BaseModel` support default values and attribute access (`state.subject`), avoiding repetitive `state.get("key", default)` boilerplate.
- **Performance at Scale:** In tight agent loops with dozens of super-steps, `TypedDict` avoids repeated Pydantic model instantiation/validation overhead.
- **Self-Documenting Contracts:** Tools like LangGraph Studio and FastAPI/LangServe schemas inspect your state schema directly.

---

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`TypedDict`** | Dictionary subtype providing static type hints only; zero runtime checks and no default values. |
| **`NotRequired[T]` / `Required[T]`** | Per-key optionality markers inside a `TypedDict` (Python 3.11+ `typing` or `typing_extensions`). |
| **`total=False`** | `TypedDict` class option making all keys optional by default (pair with `Required[T]` for mandatory keys). |
| **`dataclass`** | Standard-library class supporting typed defaults (`field(default_factory=...)`) and dot-attribute access without built-in runtime validation. |
| **`BaseModel` (Pydantic v2)** | Schema class that validates, coerces, and serializes data at runtime via `Field` constraints and `@field_validator` / `@model_validator`. |
| **Schema Coercion** | LangGraph converting raw input dicts into the configured schema object before invoking a node. |

---

## 5. How It Works Internally

When a `StateGraph` runs with each schema type:

1. **`TypedDict`:**
   - Input dict is placed directly into channels without copying into a wrapper class.
   - Nodes receive a plain Python `dict` (`state["username"]`).
   - Returned partial dicts merge directly into channels.
   - Final `.invoke()` returns a plain `dict`.
2. **`dataclass`:**
   - Channels store the field values; before entering a node, LangGraph coerces the current snapshot into a dataclass instance (applying field defaults for missing keys).
   - Nodes access fields via attributes (`state.username`) and still return a **partial `dict`** (`{"greeting": ...}`).
   - Final `.invoke()` returns a `dict` of the state fields by default.
3. **Pydantic `BaseModel`:**
   - On graph entry (and when validating updates into the model), LangGraph constructs the `BaseModel` instance, triggering Pydantic v2 validation and coercion (`"1"` → `1`, bounds checks, `@field_validator`).
   - Nodes receive a validated `BaseModel` instance (`state.priority`) and return a partial `dict` (`{"summary": ...}`).
   - Note on **recursion & performance**: Pydantic validates nested models and constraints on coercion; for deeply nested models updated inside loops, validation cost compounds.
   - Note on **output type**: LangGraph serializes the final output of `.invoke()` as a plain `dict` (matching the channel snapshot), even when the input was a `BaseModel` instance.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    RAW["Raw Input Dict"] -->|"TypedDict"| TD["Pass-through dict (zero validation)"]
    RAW -->|"dataclass"| DC["Construct dataclass (apply defaults)"]
    RAW -->|"Pydantic BaseModel"| PM["Validate & coerce (Field + validators)"]
    TD --> NODE1["Node: state['key']"]
    DC --> NODE2["Node: state.key"]
    PM --> NODE3["Node: state.key"]
    NODE1 & NODE2 & NODE3 --> DELTA["Node returns partial dict update"]
    DELTA --> CH["Channel Layer Merge"]
    CH --> OUT["Output dict from .invoke()"]
```

---

## 7. Important APIs, Classes, Methods & Parameters

| API / Construct | Module | Role |
| :--- | :--- | :--- |
| `TypedDict`, `NotRequired`, `Required` | `typing` | Static dict schema definitions and per-key optionality. |
| `dataclass`, `field(default_factory=...)` | `dataclasses` | Attribute-based schemas with safe defaults for mutable fields. |
| `BaseModel`, `Field(...)`, `field_validator` | `pydantic` | Runtime validation, numeric/string constraints, type coercion. |
| `ValidationError` | `pydantic` | Raised when Pydantic validation fails on input or coerced updates. |
| `StateGraph(schema, input_schema=..., output_schema=...)` | `langgraph.graph` | Supports mixing styles (e.g., Pydantic `input_schema` + `TypedDict` overall state!). |

---

## 8. Syntax & Code Explanations

### `TypedDict` ([code/01_typeddict_state.py](./code/01_typeddict_state.py))
```python
class ProfileState(TypedDict):
    username: str
    role: str
    greeting: NotRequired[str]
```
- `username` and `role` are required keys for static type checkers.
- `greeting` is marked `NotRequired[str]`, signaling callers that it may be absent at invocation time and populated later by `greet_user`.

### Pydantic `BaseModel` ([code/02_pydantic_state.py](./code/02_pydantic_state.py))
```python
class TicketState(BaseModel):
    subject: str = Field(min_length=3)
    priority: int = Field(default=2, ge=1, le=5)
    summary: str = ""
```
- `min_length=3` rejects `"Hi"` at runtime.
- `default=2, ge=1, le=5` sets a safe default and rejects `9`.
- Inside `format_ticket(state: TicketState)`, fields are accessed via dot notation: `state.priority`, `state.subject`.

---

## 9. Step-by-Step Implementation

1. **Choose the schema style** (start with `TypedDict` unless you explicitly need defaults or runtime validation).
2. **Mark intermediate/output keys optional** using `NotRequired[T]` (for `TypedDict`) or defaults (for `dataclass`/`BaseModel`).
3. **Use `default_factory`** for any mutable collection (`list`, `dict`, `set`) in `dataclass` or `BaseModel`.
4. **Access state consistently** (`state["key"]` for `TypedDict`, `state.key` for `dataclass`/`BaseModel`).
5. **Always return a partial `dict`** from nodes regardless of which schema style you selected.
6. **Catch `pydantic.ValidationError`** at API/CLI boundaries to surface clear user-facing errors.

---

## 10. Practical Examples (`langgraph>=1.0.0`)

### Example A: `dataclass` Schema with Safe Defaults
```python
from dataclasses import dataclass, field
from langgraph.graph import END, START, StateGraph


@dataclass
class SearchState:
    query: str
    limit: int = 5
    # Always use default_factory for mutable containers!
    results: list[str] = field(default_factory=list)


def run_search(state: SearchState) -> dict:
    return {"results": [f"Match {i} for '{state.query}'" for i in range(1, state.limit + 1)]}


builder = StateGraph(SearchState)
builder.add_node("search", run_search)
builder.add_edge(START, "search")
builder.add_edge("search", END)
app = builder.compile()
print(app.invoke({"query": "LangGraph"}))
```

### Example B: Hybrid Pattern (Pydantic Entry + Fast `TypedDict` Internals)
```python
from typing import NotRequired, TypedDict
from pydantic import BaseModel, Field
from langgraph.graph import END, START, StateGraph


class StrictInput(BaseModel):
    subject: str = Field(min_length=3)
    priority: int = Field(default=2, ge=1, le=5)


class FastOverallState(TypedDict):
    subject: str
    priority: int
    summary: NotRequired[str]


def format_ticket(state: FastOverallState) -> dict:
    return {"summary": f"[P{state['priority']}] {state['subject']}"}


builder = StateGraph(FastOverallState, input_schema=StrictInput)
builder.add_node("format_ticket", format_ticket)
builder.add_edge(START, "format_ticket")
builder.add_edge("format_ticket", END)
```

---

## 11. Expected Output

> **Illustrative Output** (since `langgraph` is not preinstalled in this audit environment; run locally with `langgraph>=1.0.0`):

For `01_typeddict_state.py`:
```text
{'username': 'swapnil', 'role': 'engineer', 'greeting': 'Hi swapnil (engineer)!'}
```

For `02_pydantic_state.py`:
```text
Valid: {'subject': 'Login issue', 'priority': 1, 'summary': '[P1] Login issue'}
Validation error as expected: 2 validation errors for TicketState
subject
  String should have at least 3 characters [type=string_too_short, input_value='Hi', input_type=str]
priority
  Input should be less than or equal to 5 [type=less_than_equal, input_value=9, input_type=int]
```

---

## 12. Real-World Applications

- **`TypedDict`:** High-throughput agent loops, ReAct agents, internal multi-node RAG graphs.
- **`dataclass`:** Research prototypes and workflows wanting ergonomic defaults without pulling Pydantic into every internal hop.
- **Pydantic `BaseModel`:** Customer-facing REST/webhook entrypoints, structured LLM extraction targets, regulated financial/healthcare workflows enforcing strict invariants.

---

## 13. Advantages & Limitations

| Style | Key Advantage | Key Limitation |
| :--- | :--- | :--- |
| `TypedDict` | Zero runtime overhead; native Python dict; simplest checkpoint serialization. | No defaults; invalid types slip through at runtime unless validated manually. |
| `dataclass` | Clean attribute syntax; native default values & `default_factory`. | Still no runtime type validation; mutable default mistake raises `ValueError` at class definition. |
| Pydantic `BaseModel` | Strong runtime validation, coercion, custom validators, JSON schema generation. | Validation overhead per coercion; custom/nested objects can complicate checkpoint serialization. |

---

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Writing `tags: list[str] = []` in a `@dataclass` | `ValueError: mutable default <class 'list'> for field tags is not allowed` | Use `tags: list[str] = field(default_factory=list)`. |
| Accessing `state["priority"]` on a Pydantic `BaseModel` or `dataclass` | `TypeError: 'TicketState' object is not subscriptable` | Use attribute syntax: `state.priority`. |
| Returning a full `BaseModel` from a node | Unexpected validation/merging errors or redundant overwrites | Return a partial `dict` of changed keys: `{"summary": ...}`. |
| Expecting `TypedDict` to reject `"priority": "high"` when typed `int` | Wrong value silently enters the graph | Use Pydantic `BaseModel` (at least as `input_schema`) if runtime enforcement is required. |
| Expecting `.invoke()` on a Pydantic-backed graph to return a `BaseModel` instance | `AttributeError: 'dict' object has no attribute 'summary'` | Remember LangGraph returns a `dict` by default; re-hydrate with `TicketState(**result)` if you need a model instance. |
| Storing arbitrary non-JSON-safe Python classes inside Pydantic fields | Checkpointer fails to serialize `BaseModel` dumps | Keep fields JSON/msgpack friendly (`str`, `int`, nested `BaseModel`, `dict`, `list`). |

---

## 15. Best Practices

1. **Default to `TypedDict`** for internal graph state where speed and simplicity matter.
2. **Validate at the boundary:** Pair a Pydantic `input_schema` with a `TypedDict` internal state to get strict entry checks without per-step overhead.
3. **Never share mutable default objects** across instances—always use `default_factory`.
4. **Keep `NotRequired` vs default clear:** Use `NotRequired[T]` on `TypedDict` keys written by downstream nodes so callers know they don't have to pass dummy values.
5. **Test invalid inputs explicitly** when using Pydantic so you confirm constraints fire as intended.

---

## 16. Comparison with Related Concepts

| Feature | `TypedDict` | `dataclass` | Pydantic `BaseModel` |
| :--- | :---: | :---: | :---: |
| Static typing (`mypy`/`pyright`) | Yes | Yes | Yes |
| Runtime type validation | No | No | Yes |
| Automatic type coercion | No | No | Yes |
| Default values supported | No | Yes | Yes |
| Access style inside nodes | `state["k"]` | `state.k` | `state.k` |
| Node return value | Partial `dict` | Partial `dict` | Partial `dict` |
| Final `.invoke()` return | `dict` | `dict` | `dict` |
| Runtime performance | Fastest | Fast | Slight overhead |
| Best suited for | Most production graphs | Clean defaults without validation | Strict API/input boundaries |

---

## 17. Key Takeaways

- LangGraph supports `TypedDict`, `dataclass`, and Pydantic `BaseModel` interchangeably inside `StateGraph`.
- `TypedDict` gives zero-overhead static typing; `dataclass` adds defaults and dot access; `BaseModel` adds runtime validation and coercion.
- Regardless of schema style, nodes return partial **dictionaries** of updated keys.
- Combining a Pydantic `input_schema` with a `TypedDict` overall schema delivers the best of both worlds.

---

## 18. Interview Questions & Answers

**Q1: When would you choose `TypedDict` over Pydantic `BaseModel` in LangGraph?**
> Choose `TypedDict` for most internal production workflows where inputs are already validated upstream and you want maximum performance, simple checkpoint serialization, and minimal boilerplate. Choose Pydantic `BaseModel` when untrusted external input, complex constraints, coercion, or custom validators must be enforced at runtime.

**Q2: How do you handle optional keys in a `TypedDict` state schema?**
> Either annotate specific keys with `NotRequired[T]` (keeping the rest mandatory by default), or declare `class MyState(TypedDict, total=False):` and mark mandatory keys with `Required[T]`.

**Q3: Why do mutable defaults like `items: list[str] = []` fail or cause bugs in schemas?**
> In Python `dataclass`, mutable defaults raise a `ValueError` at class creation because a single list instance would otherwise be shared across every state object. Always use `field(default_factory=list)` (or `Field(default_factory=list)` in Pydantic) so each instance receives a fresh list.

**Q4: Inside a LangGraph node using a Pydantic `BaseModel` schema, how do you read and return state?**
> You read fields using attribute access (`state.subject`), because LangGraph coerces the snapshot into a `BaseModel` instance. You still return a **partial `dict`** (e.g., `{"summary": ...}`) containing only the keys you modified.

**Q5: What serialization difference should you watch for when using Pydantic models with checkpointers?**
> Nested custom Python objects, non-JSON types, or unconfigured `arbitrary_types_allowed=True` fields can fail msgpack/JSON checkpointing. Keep Pydantic fields standard serializable types and keep validation lightweight to avoid overhead across many super-steps.

**Q6: Can you mix Pydantic and `TypedDict` in the same `StateGraph`?**
> Yes. In LangGraph `>=1.0.0`, you can pass `StateGraph(InternalTypedDict, input_schema=StrictPydanticInput, output_schema=PublicTypedDict)` so runtime validation executes cleanly at the boundary while internal super-steps remain fast.

---

## 19. Official Documentation & References

- [LangGraph Schemas (`TypedDict` / `dataclass` / Pydantic)](https://docs.langchain.com/oss/python/langgraph/graph-api#schema)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Pydantic v2 Documentation](https://docs.pydantic.dev/latest/)
- [Python `typing.TypedDict` Docs](https://docs.python.org/3/library/typing.html#typing.TypedDict)
- [Python `dataclasses` Docs](https://docs.python.org/3/library/dataclasses.html)
