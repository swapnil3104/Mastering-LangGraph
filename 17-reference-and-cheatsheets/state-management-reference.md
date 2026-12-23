# State Management Reference (`langgraph >= 1.0.0`)

Quick reference for defining schemas, choosing reducers, handling message histories, isolating public/private contracts, and avoiding state merge errors.

---

## 1. Choosing a State Schema

| Schema Type | Runtime Validation | Default Values | Performance | Best Fit |
| :--- | :---: | :---: | :---: | :--- |
| `TypedDict` | No (static typing) | Manual / `NotRequired` | Fastest | Default choice for almost all graphs |
| `dataclasses.dataclass` | No (static typing) | `field(default_factory=...)` | Very fast | Attribute access (`state.count`) + clean defaults |
| Pydantic `BaseModel` | Yes (strict coercion) | Built-in defaults & validators | Slight overhead | Strict API/graph input boundaries & nested models |
| `MessagesState` | No (`TypedDict` subclass) | `messages` with `add_messages` | Fastest | Standard conversational and tool-calling agents |

> **Tip:** Nodes always return a plain partial `dict` update (or `Command(update={...})`), even when the graph schema is a `dataclass` or Pydantic `BaseModel`.

---

## 2. Channel Merge Rules & Reducers

Every key in a state schema maps to an internal **channel**:

- **No reducer (default `LastValue` channel):** Overwrites the previous value. Raises `InvalidUpdateError` if two parallel nodes write the same key in the same super-step.
- **With reducer (`Annotated[T, reducer_fn]` -> `BinaryOperatorAggregate` channel):** Calls `reducer_fn(existing, update)` sequentially on each incoming update, making parallel fan-out/fan-in safe.

```python
import operator
from typing import Annotated, TypedDict
from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


def merge_unique(left: list[str], right: list[str]) -> list[str]:
    """Order-preserving deduplication reducer."""
    return list(dict.fromkeys([*left, *right]))


def keep_max(left: int, right: int) -> int:
    """Monotonic max reducer for parallel scoring."""
    return max(left, right)


def merge_dicts(left: dict[str, str], right: dict[str, str]) -> dict[str, str]:
    """Shallow dict merge where later keys override earlier keys."""
    return {**(left or {}), **(right or {})}


class AppState(TypedDict):
    status: str                                          # overwrite (single writer)
    events: Annotated[list[str], operator.add]           # list append
    tags: Annotated[list[str], merge_unique]             # deduplicated append
    high_score: Annotated[int, keep_max]                 # commutative numeric merge
    metadata: Annotated[dict[str, str], merge_dicts]     # shallow dict merge
    messages: Annotated[list[AnyMessage], add_messages]  # ID-based upsert / delete
```

---

## 3. `add_messages` & `RemoveMessage` Semantics

`add_messages(left, right)` handles conversation history safely:

1. **Coercion:** Accepts `BaseMessage` instances, `(role, content)` tuples, or OpenAI-style dicts and converts them to LangChain message objects.
2. **ID Assignment:** Automatically assigns a UUID `id` to any message missing one.
3. **Upsert by ID:** If a new message carries an `id` matching an existing message, it **replaces** that message in place rather than duplicating it.
4. **Deletion:** Passing `RemoveMessage(id=msg.id)` removes that message; `RemoveMessage(id=REMOVE_ALL_MESSAGES)` clears the full list.

```python
from langchain_core.messages import RemoveMessage
from langgraph.graph.message import REMOVE_ALL_MESSAGES


def trim_history(state: AppState) -> dict:
    """Keep only the latest 6 messages."""
    to_remove = [RemoveMessage(id=m.id) for m in state["messages"][:-6] if m.id]
    return {"messages": to_remove}


def reset_history(state: AppState) -> dict:
    return {"messages": [RemoveMessage(id=REMOVE_ALL_MESSAGES)]}
```

---

## 4. Multiple Schemas (Input, Output, Internal, Private)

Isolate public API contracts from internal scratchpads, retry counts, and raw retrieved documents:

```python
from typing import TypedDict
from langgraph.graph import END, START, StateGraph


class PublicInput(TypedDict):
    question: str


class PublicOutput(TypedDict):
    answer: str


class InternalState(PublicInput, PublicOutput):
    retrieved_docs: list[str]
    scratchpad: str


builder = StateGraph(
    InternalState,
    input_schema=PublicInput,
    output_schema=PublicOutput,
)
```

---

## 5. Serialization Checklist (for Checkpointing)

Keep state **minimal and serializable** so checkpoints stay fast and replayable:

- Prefer JSON-safe primitives (`str`, `int`, `float`, `bool`, `None`), `list`, `dict`, `AnyMessage`, and Pydantic models.
- Never store open database connections, HTTP clients, file handles, locks, or lambdas in state.
- Pass runtime clients and credentials via `context_schema` + `Runtime[Context]`, not state.
- Avoid mutating `state["items"]` in place (`state["items"].append(...)`) — return a new list/delta instead so reducers and checkpoint diffs behave deterministically.

---

## 6. Official References

- [Use the Graph API — State](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Graph API Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Persistence & Serialization](https://docs.langchain.com/oss/python/langgraph/persistence)
- [Add Memory](https://docs.langchain.com/oss/python/langgraph/add-memory)
