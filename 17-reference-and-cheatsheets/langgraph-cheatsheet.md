# LangGraph Cheatsheet (`langgraph >= 1.0.0`)

A single-page, scan-friendly reference for daily LangGraph engineering, debugging, and interview review. All snippets target **`langgraph >= 1.0.0`**, **`langchain >= 1.0.0`**, and **`python >= 3.11`**.

> **v1.0 Quick Check:** Use `create_agent` from `langchain.agents` (replaces deprecated `langgraph.prebuilt.create_react_agent`), `context_schema` (replaces `config_schema`), `input_schema`/`output_schema` (replaces `input`/`output`), `InMemorySaver` from `langgraph.checkpoint.memory`, and `StateGraph` with `MessagesState` (replaces `MessageGraph`).

---

## 1. Minimal Stateful Graph (Build → Compile → Invoke)

```python
from typing import TypedDict
from langgraph.graph import END, START, StateGraph


class State(TypedDict):
    text: str
    steps: int


def normalize(state: State) -> dict:
    return {"text": state["text"].strip().upper(), "steps": state["steps"] + 1}


builder = StateGraph(State)
builder.add_node("normalize", normalize)
builder.add_edge(START, "normalize")
builder.add_edge("normalize", END)

app = builder.compile()
result = app.invoke({"text": "  hello langgraph  ", "steps": 0})
# -> {'text': 'HELLO LANGGRAPH', 'steps': 1}
```

---

## 2. Reducers & `MessagesState`

```python
import operator
from typing import Annotated, TypedDict
from langchain_core.messages import AnyMessage
from langgraph.graph import MessagesState
from langgraph.graph.message import add_messages


def merge_unique(left: list[str], right: list[str]) -> list[str]:
    """Custom reducer preserving order while removing duplicates."""
    return list(dict.fromkeys([*left, *right]))


class RichState(TypedDict):
    score: int                                           # last-write-wins overwrite
    logs: Annotated[list[str], operator.add]             # append lists
    tags: Annotated[list[str], merge_unique]             # deduplicated append
    messages: Annotated[list[AnyMessage], add_messages]  # ID-aware upsert/remove


# Built-in shortcut for chat graphs:
class ChatState(MessagesState):
    summary: str
```

---

## 3. Conditional Routing & Bounded Cycles

```python
from typing import Literal


def route(state: State) -> Literal["retry", "done"]:
    if state["steps"] < 3:
        return "retry"
    return "done"


builder.add_conditional_edges(
    "work",
    route,
    {"retry": "work", "done": END},
)

# Guard against infinite loops at runtime:
app.invoke(initial_state, config={"recursion_limit": 25})
```

---

## 4. `Command`, `Send`, and `interrupt`

```python
from typing import Literal
from langgraph.types import Command, Send, interrupt

# 1) Combined state update + dynamic jump (no separate edge required)
def router_node(state: State) -> Command[Literal["approve", "reject"]]:
    if state["steps"] >= 2:
        return Command(update={"text": "READY"}, goto="approve")
    return Command(update={"text": "HOLD"}, goto="reject")

# Escalate from a subgraph back to its parent graph:
# return Command(update={"result": "done"}, goto="parent_step", graph=Command.PARENT)

# 2) Dynamic map-reduce fan-out
def fan_out(state: dict) -> list[Send]:
    return [Send("worker", {"item": item}) for item in state["items"]]

# 3) Human-in-the-loop pause (requires a checkpointer + thread_id)
def human_review(state: State) -> dict:
    decision = interrupt({"question": "Approve draft?", "draft": state["text"]})
    return {"text": state["text"] if decision == "yes" else "REJECTED"}
```

Resuming a paused interrupt:

```python
config = {"configurable": {"thread_id": "review-001"}}
paused = app.invoke(initial_input, config=config)
# Later, after human input arrives:
final = app.invoke(Command(resume="yes"), config=config)
```

---

## 5. Short-Term Persistence (Checkpointer) vs Long-Term Memory (Store)

```python
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore

app = builder.compile(
    checkpointer=InMemorySaver(),  # thread-scoped snapshots (dev/tests)
    store=InMemoryStore(),         # cross-thread key/value memory
)

cfg = {"configurable": {"thread_id": "user-123"}, "recursion_limit": 25}
app.invoke({"text": "hi", "steps": 0}, config=cfg)

# Inspect & time travel
latest = app.get_state(cfg)
history = list(app.get_state_history(cfg))
app.update_state(cfg, {"text": "PATCHED"})
```

---

## 6. Runtime Context Injection (`context_schema`)

```python
from dataclasses import dataclass
from langgraph.graph import StateGraph
from langgraph.runtime import Runtime


@dataclass
class AppContext:
    user_id: str
    tier: str = "standard"


def greet(state: State, runtime: Runtime[AppContext]) -> dict:
    return {"text": f"[{runtime.context.tier}] {runtime.context.user_id}: {state['text']}"}


builder = StateGraph(State, context_schema=AppContext)
builder.add_node("greet", greet)
# ...
app = builder.compile()
app.invoke({"text": "hi", "steps": 0}, context=AppContext(user_id="alice", tier="pro"))
```

---

## 7. Streaming Modes

| Mode | Emits | Typical Use Case |
| :--- | :--- | :--- |
| `"values"` | Full state snapshot after each super-step | Debug UIs, live state panels |
| `"updates"` | `{node_name: partial_update}` per node completion | Progress logs, step feeds |
| `"messages"` | `(message_chunk, metadata)` tokens from LLMs | Real-time chat typing UX |
| `"custom"` | Arbitrary payloads written via `get_stream_writer()` | Custom status badges, metrics |
| `"debug"` | Full checkpoint & task lifecycle trace events | Deep troubleshooting |

Combine modes by passing a list: `app.stream(inputs, config=cfg, stream_mode=["updates", "messages"])`.

---

## 8. High-Level Prebuilt Agent (`langchain >= 1.0.0`)

```python
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver

agent = create_agent(
    model="openai:gpt-4o-mini",
    tools=[my_tool],
    system_prompt="You are a concise engineering assistant.",
    checkpointer=InMemorySaver(),
)
```

---

## 9. Visualization & Debugging

```python
graph = app.get_graph(xray=True)
print(graph.draw_mermaid())      # Paste into Mermaid Live Editor or Markdown
print(graph.draw_ascii())        # Requires optional `grandalf` package
png_bytes = graph.draw_mermaid_png()
```

---

## 10. Retry & Cache Policies

```python
from langgraph.types import RetryPolicy, CachePolicy

builder.add_node(
    "fetch_api",
    fetch_api,
    retry_policy=RetryPolicy(max_attempts=3, initial_interval=0.5),
    cache_policy=CachePolicy(ttl=60),
)
```

---

## 11. See Also

- [Graph API Reference](./graph-api-reference.md)
- [State Management Reference](./state-management-reference.md)
- [Common Errors & Fixes](./common-errors.md)
- [Useful Commands](./useful-commands.md)
- [Official LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
