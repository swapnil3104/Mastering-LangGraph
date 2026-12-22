# 🧩 Core Concepts of LangGraph

> Master the foundational primitives of every LangGraph application: **State**, **Schemas**, **Reducers**, **Nodes**, **Edges**, **Conditional Routing**, **`Command`**, **`Send`**, **Checkpointers**, **Stores**, and **Streaming**.

---

## 📑 Table of Contents

1. [🎯 The 8 Essential Primitives Overview](#-1-the-8-essential-primitives-overview)
2. [📦 State & Schemas (`TypedDict`, Dataclass, Pydantic)](#-2-state--schemas-typeddict-dataclass-pydantic)
3. [🧮 Reducers: Merging State Updates Safely](#-3-reducers-merging-state-updates-safely)
4. [⚙️ Nodes: The Computational Units](#-4-nodes-the-computational-units)
5. [🔗 Edges & Conditional Routing](#-5-edges--conditional-routing)
6. [🚦 Modern Control Flow: `Command` & `Send`](#-6-modern-control-flow-command--send)
7. [💾 Persistence: Checkpointers vs Long-Term Stores](#-7-persistence-checkpointers-vs-long-term-stores)
8. [✋ Human-in-the-Loop (`interrupt`) & Config](#-8-human-in-the-loop-interrupt--config)
9. [📡 Streaming Modes](#-9-streaming-modes)
10. [📐 Formal Reducer & State Semantics](#-10-formal-reducer--state-semantics)
11. [🧪 Mini-Project: Multi-Step Support Ticket Triage Graph](#-11-mini-project-multi-step-support-ticket-triage-graph)
12. [⚠️ Common Mistakes & Best Practices](#-12-common-mistakes--best-practices)
13. [🎤 Interview Points](#-13-interview-points)
14. [⚡ Quick Revision](#-14-quick-revision)
15. [📖 Official Documentation & References](#-15-official-documentation--references)

---

## 🎯 1. The 8 Essential Primitives Overview

```mermaid
flowchart TB
    CFG["RunnableConfig (thread_id, recursion_limit)"] --> G["Compiled StateGraph"]
    G --> S["State Schema + Reducers"]
    G --> N["Nodes (Functions receiving State)"]
    G --> E["Edges (Static / Conditional / Command / Send)"]
    G --> CP["Checkpointer (Short-Term Thread Memory)"]
    G --> ST["Store (Long-Term Cross-Thread Memory)"]
    G --> STR["Streaming Output"]
```

| Primitive | Role | Key API |
| :--- | :--- | :--- |
| **State** | Shared, typed data structure flowing through the graph | `TypedDict`, `@dataclass`, `BaseModel` |
| **Reducer** | Defines how updates merge into a state key | `Annotated[T, reducer_fn]`, `add_messages` |
| **Node** | Function executing logic and returning partial updates | `builder.add_node("name", fn)` |
| **Edge** | Static or dynamic routing between nodes | `add_edge`, `add_conditional_edges` |
| **`START` / `END`** | Virtual entry and exit sentinels | `from langgraph.graph import START, END` |
| **`Command`** | Update state *and* route dynamically in one return | `Command(update={...}, goto="next")` |
| **`Send`** | Dynamic map-reduce fan-out to parallel nodes | `Send("worker", payload)` |
| **Checkpointer** | Saves/loads state snapshots per `thread_id` | `InMemorySaver`, SQLite, Postgres |

---

## 📦 2. State & Schemas (`TypedDict`, Dataclass, Pydantic)

State is the **single source of truth** passed into every node. You can also define **separate Input, Output, and Private schemas** so internal scratchpad keys are hidden from callers!

| Schema Type | Runtime Validation | Performance | Best Use Case |
| :--- | :---: | :---: | :--- |
| **`TypedDict`** *(default)* | ❌ Static (type checker) | Fastest | Most production graphs |
| **`@dataclass`** | ❌ Minimal | Fast | Default values, lightweight objects |
| **Pydantic `BaseModel`** | ✅ Strict runtime | Slight overhead | Strict API contracts, nested validation |

```python
from typing import TypedDict, Annotated
from langgraph.graph.message import add_messages
from langchain_core.messages import AnyMessage

# Explicit Input / Output filtering
class InputState(TypedDict):
    user_query: str

class OutputState(TypedDict):
    final_answer: str

# Full internal state (extends both + private scratchpad)
class OverallState(InputState, OutputState):
    messages: Annotated[list[AnyMessage], add_messages]
    internal_score: float
```

---

## 🧮 3. Reducers: Merging State Updates Safely

Without a reducer, returning `{"key": new_value}` **overwrites** the previous value. With a reducer, LangGraph calls `reducer(current_value, update_value)`.

| Reducer Pattern | Behavior | Typical Key |
| :--- | :--- | :--- |
| **None (default)** | **Last-write-wins overwrite** | `summary`, `status`, `retry_count` |
| `operator.add` | **Concatenate lists** / sum numbers | `logs`, `sources`, `total_cost` |
| `add_messages` | **Append messages, deduplicate/update by `id`** | `messages` |
| **Custom function** | Arbitrary merge logic (e.g., dict deep-merge) | `metadata`, `scores` |

```python
import operator
from typing import Annotated, TypedDict

def keep_max(old: int, new: int) -> int:
    return max(old, new)

class MetricsState(TypedDict):
    current_step: str                         # Overwrite
    events: Annotated[list[str], operator.add]  # Append
    peak_score: Annotated[int, keep_max]      # Custom reducer
```

> **Why reducers matter for parallelism:** If two parallel nodes both return `{"events": ["done"]}`, `operator.add` merges them into `["done", "done"]`. Without a reducer, LangGraph raises `InvalidUpdateError` for conflicting writes in the same super-step!

---

## ⚙️ 4. Nodes: The Computational Units

A node is a standard Python function (sync or `async`). It can accept `state`, and optionally `config: RunnableConfig`, `runtime`, or `store`.

```python
from langchain_core.runnables import RunnableConfig

def my_node(state: MetricsState, config: RunnableConfig) -> dict:
    # Read config safely
    user = config.get("configurable", {}).get("user_id", "anon")
    # Return ONLY the keys you want to update
    return {
        "current_step": "processed",
        "events": [f"handled for {user}"],
        "peak_score": 85,
    }
```

### Node Design Rules
- Return a **partial dict** (delta), never mutate `state` in place.
- Keep nodes **focused and cohesive**—easier to test, trace, and retry.
- Use `async def` for I/O-bound nodes (HTTP, LLM, DB) in concurrent services.

---

## 🔗 5. Edges & Conditional Routing

| Edge Type | API | Use Case |
| :--- | :--- | :--- |
| **Normal Edge** | `builder.add_edge("a", "b")` | Fixed sequence `a -> b` |
| **Conditional Edge** | `builder.add_conditional_edges("a", router_fn, path_map)` | Branching / cycles based on state |
| **Fan-Out Edges** | Two `add_edge("a", "b")` + `add_edge("a", "c")` | Parallel execution in same super-step |
| **Entry Point** | `builder.add_edge(START, "a")` | Where execution starts |
| **Exit Point** | `builder.add_edge("z", END)` | Terminating branch |

```python
from typing import Literal

def router(state: dict) -> Literal["fast_path", "deep_path"]:
    return "fast_path" if state.get("simple") else "deep_path"

# Passing path_map makes diagram visualization accurate!
builder.add_conditional_edges(
    "classify",
    router,
    {"fast_path": "quick_reply", "deep_path": "research_node"},
)
```

---

## 🚦 6. Modern Control Flow: `Command` & `Send`

### 6.1 `Command` (State Update + Dynamic Jump)

When a node needs to *both* update state *and* decide where to go next (for example, agent handoffs), return a `Command` instead of splitting logic across a node + router function:

```python
from typing import Literal
from langgraph.types import Command

def triage_node(state: dict) -> Command[Literal["billing", "support"]]:
    if "invoice" in state["query"].lower():
        return Command(update={"department": "billing"}, goto="billing")
    return Command(update={"department": "support"}, goto="support")
```

### 6.2 `Send` (Dynamic Parallel Map-Reduce)

When the number of parallel tasks isn't known until runtime (e.g., summarize *N* documents), return a list of `Send` objects from a conditional edge:

```python
from langgraph.types import Send

def dispatch_sections(state: dict) -> list[Send]:
    return [Send("summarize_section", {"section": s}) for s in state["sections"]]
```

```mermaid
flowchart LR
    D["Plan Topics"] --> S1["Send: Worker 1"]
    D --> S2["Send: Worker 2"]
    D --> S3["Send: Worker N"]
    S1 & S2 & S3 --> R["Reduce / Synthesize"]
```

---

## 💾 7. Persistence: Checkpointers vs Long-Term Stores

| Feature | Checkpointer (Short-Term Memory) | Store (Long-Term Memory) |
| :--- | :--- | :--- |
| **Scope** | Single conversation / workflow (`thread_id`) | Across **all** threads & sessions (namespaced) |
| **What It Stores** | Full state snapshots at each super-step | User preferences, learned facts, profiles, memories |
| **Enables** | Resume, HITL interrupts, time travel | Personalization, cross-session recall |
| **Dev Backend** | `InMemorySaver` | `InMemoryStore` |
| **Prod Backend** | `PostgresSaver` / `SqliteSaver` | `PostgresStore` (with optional vector index) |

---

## ✋ 8. Human-in-the-Loop (`interrupt`) & Config

Call `interrupt(payload)` inside a node to **pause execution**, persist the checkpoint, and return control to the caller. Resume later using `Command(resume=human_input)` with the **same `thread_id`**.

```python
from langgraph.types import interrupt, Command

def approval_node(state: dict) -> dict:
    decision = interrupt({"question": "Approve refund?", "amount": state["amount"]})
    return {"approved": bool(decision)}

# Initial call pauses at interrupt()
# config = {"configurable": {"thread_id": "ticket-42"}}
# graph.invoke({"amount": 250}, config=config)

# Later, resume with human decision:
# graph.invoke(Command(resume=True), config=config)
```

---

## 📡 9. Streaming Modes

| `stream_mode` | Emitted Data | Best Use Case |
| :--- | :--- | :--- |
| `"values"` | Full state snapshot after each super-step | Debugging, state dashboards |
| `"updates"` | Only the node's returned delta `{node: patch}` | Activity feeds, step progress |
| `"messages"` | LLM tokens + metadata as generated | Chat UIs (token-by-token UX) |
| `"custom"` | Arbitrary payloads via stream writer | Custom progress bars / tool logs |
| `"debug"` | Maximum execution metadata | Deep diagnostics |

---

## 📐 10. Formal Reducer & State Semantics

For a state key $k$ with reducer $r_k$, receiving concurrent updates $\{u_1, u_2, \dots, u_m\}$ during super-step $t$:

# Sequential Reducer Fold

$$
s_{t+1}[k] = r_k\!\Big(\cdots r_k\!\big(r_k(s_t[k], u_1), u_2\big) \cdots, u_m\Big)
$$

# Commutativity Requirement for Deterministic Parallelism

When parallel nodes run in arbitrary completion order, deterministic state merging requires:

$$
r_k(x, u_1, u_2) \equiv r_k(x, u_2, u_1)
$$

*(For example, set union, `max`, or numeric addition are commutative; ordered list appends depend on super-step node ordering if unguarded.)*

---

## 🧪 11. Mini-Project: Multi-Step Support Ticket Triage Graph

Combines **State + Reducers (`operator.add`) + `Command` routing + Checkpointing + Audit log**:

```python
import operator
from typing import Annotated, TypedDict, Literal
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from langgraph.checkpoint.memory import InMemorySaver

class TicketState(TypedDict):
    ticket: str
    category: str
    response: str
    audit: Annotated[list[str], operator.add]

def classify_ticket(state: TicketState) -> Command[Literal["billing_handler", "tech_handler"]]:
    text = state["ticket"].lower()
    if any(k in text for k in ["charge", "invoice", "refund"]):
        return Command(
            update={"category": "billing", "audit": ["classified:billing"]},
            goto="billing_handler",
        )
    return Command(
        update={"category": "technical", "audit": ["classified:technical"]},
        goto="tech_handler",
    )

def billing_handler(state: TicketState) -> dict:
    return {
        "response": "Your billing request has been queued for our Finance team.",
        "audit": ["handled:billing"],
    }

def tech_handler(state: TicketState) -> dict:
    return {
        "response": "A technical engineer is reviewing your issue logs.",
        "audit": ["handled:technical"],
    }

builder = StateGraph(TicketState)
builder.add_node("classify", classify_ticket)
builder.add_node("billing_handler", billing_handler)
builder.add_node("tech_handler", tech_handler)

builder.add_edge(START, "classify")
builder.add_edge("billing_handler", END)
builder.add_edge("tech_handler", END)

app = builder.compile(checkpointer=InMemorySaver())
cfg = {"configurable": {"thread_id": "ticket-101"}}
out = app.invoke({"ticket": "Duplicate charge on my invoice!", "audit": []}, config=cfg)
print(out)
```

---

## ⚠️ 12. Common Mistakes & Best Practices

| ❌ Common Mistake | ✅ Best Practice |
| :--- | :--- |
| Two parallel nodes writing the same non-reduced key | Attach a reducer or write to distinct keys |
| Using `InMemorySaver` in multi-worker production | Use `PostgresSaver` for durable shared state |
| Forgetting type annotation `Command[Literal[...]]` | Annotate destinations so LangGraph can draw edges accurately |
| Mutating `state["items"].append(x)` directly | Return `{"items": [x]}` with an `operator.add` reducer |
| Missing `id` handling when updating chat messages | Use `add_messages`, which handles appends, edits, and removals by `id` |

---

## 🎤 13. Interview Points

- **Q1: What happens when two parallel nodes write to the same key without a reducer?**  
  *LangGraph raises an `InvalidUpdateError` because overwrite semantics are ambiguous in concurrent writes.*
- **Q2: Compare `add_conditional_edges` vs `Command`.**  
  *`add_conditional_edges` cleanly separates computation (node) from routing (edge function). `Command` combines state updates and dynamic routing inside a single node—ideal for agent handoffs.*
- **Q3: Differentiate Checkpointer vs Store.**  
  *Checkpointers manage **thread-scoped** execution snapshots (short-term memory & durability). Stores manage **cross-thread** namespaced data (long-term memory & user profiles).*

---

## ⚡ 14. Quick Revision

- **Core trio:** `State` (what is remembered) + `Nodes` (what happens) + `Edges` (what happens next).
- **Concurrency rule:** Same-step writes to a shared key require a **reducer**.
- **Power trio:** `Command` (update + jump), `Send` (dynamic fan-out), `interrupt` (HITL pause/resume).
- **Memory duo:** `Checkpointer` = thread snapshots; `Store` = cross-thread knowledge.

```mermaid
flowchart LR
    S["State (TypedDict)"] --> R["Reducers (add, add_messages)"]
    R --> N["Nodes (partial updates)"]
    N --> E["Edges / Command / Send"]
    E --> P["Checkpointer + Store"]
```

---

## 📖 15. Official Documentation & References

| Resource | URL |
| :--- | :--- |
| **Graph API Concepts** | https://docs.langchain.com/oss/python/langgraph/graph-api |
| **Persistence & Memory** | https://docs.langchain.com/oss/python/langgraph/persistence |
| **Streaming Guide** | https://docs.langchain.com/oss/python/langgraph/streaming |
| **Interrupts (Human-in-the-Loop)** | https://docs.langchain.com/oss/python/langgraph/interrupts |
| **Previous Note** | [langgraph-vs-langchain.md](./langgraph-vs-langchain.md) |
| **Next Recommended Note** | [architecture-overview.md](./architecture-overview.md) |
