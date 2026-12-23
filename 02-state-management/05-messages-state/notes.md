# Notes — MessagesState

## 1. Introduction

Conversational AI agents revolve around an evolving list of messages—user prompts, assistant replies, system instructions, and tool calls/results. If you store chat history as a plain `Annotated[list[AnyMessage], operator.add]`, you immediately hit serious limitations: retries duplicate messages, streaming drafts cannot overwrite earlier versions, and you cannot prune old turns to prevent context-window overflow.

LangGraph provides **`MessagesState`** and the **`add_messages`** reducer specifically to solve message-history management cleanly.

---

## 2. What Are `MessagesState` and `add_messages`?

- **`MessagesState`** is a built-in `TypedDict` in `langgraph.graph` with one preconfigured field:
  ```python
  class MessagesState(TypedDict):
      messages: Annotated[list[AnyMessage], add_messages]
  ```
- **`add_messages`** (from `langgraph.graph.message`) is a specialized reducer that handles:
  1. **Coercion:** Converts message-like tuples (`("human", "hi")`) and dicts (`{"role": "user", "content": "hi"}`) into `BaseMessage` objects.
  2. **Auto-ID Assignment:** Generates a UUID `id` string for any message that lacks one.
  3. **Upsert by ID:** If an incoming message has the same `id` as an existing message, it **replaces** that message in place rather than appending a duplicate.
  4. **Deletion via `RemoveMessage`:** Removes the message matching `RemoveMessage(id=...)` (or clears the whole list with `RemoveMessage(id=REMOVE_ALL_MESSAGES)`).

---

## 3. Why It Is Important

- **Idempotent Retries & Editing:** Re-emitting an updated answer with the same `id` safely overwrites the draft instead of duplicating it.
- **Memory & Token Control:** Removing old turns with `RemoveMessage` prevents $O(N^2)$ cumulative prompt-token growth over long sessions.
- **Unified Graph Design:** Subclassing `MessagesState` lets you carry `messages` alongside custom workflow fields (`summary`, `user_id`, `turn_count`) without needing the deprecated `MessageGraph`.
- **Smooth Checkpointing:** Consistent message IDs keep thread histories debuggable across replays and human-in-the-loop edits.

---

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`MessagesState`** | Built-in `TypedDict` containing `messages: Annotated[list[AnyMessage], add_messages]`. |
| **`add_messages`** | Message-aware reducer supporting coercion, UUID assignment, ID upsert, and `RemoveMessage`. |
| **Message-like Representation** | Shorthand accepted by `add_messages`: `BaseMessage`, `(role, content)` tuple, `{"role": ..., "content": ...}` dict, or raw string. |
| **Upsert by ID** | Replacing an existing message in place at its original index when an incoming message shares the same `id`. |
| **`RemoveMessage`** | Special sentinel message (`langchain_core.messages.RemoveMessage`) instructing `add_messages` to delete a message by its `id`. |
| **`REMOVE_ALL_MESSAGES`** | Constant in `langgraph.graph.message`; passing `RemoveMessage(id=REMOVE_ALL_MESSAGES)` clears all prior messages before applying subsequent messages in the same update batch. |

---

## 5. How It Works Internally

When `add_messages(left, right)` executes inside the `BinaryOperatorAggregate` channel:

1. **Normalize inputs:** Wraps non-list inputs as single-element lists and calls `convert_to_messages` so dicts/tuples become proper `BaseMessage` instances (`HumanMessage`, `AIMessage`, etc.).
2. **Assign missing IDs:** Iterates through `left` and `right`; if `msg.id is None`, assigns `str(uuid.uuid4())`.
3. **Handle `REMOVE_ALL_MESSAGES`:** If `right` contains a `RemoveMessage(id=REMOVE_ALL_MESSAGES)`, all messages prior to that marker are discarded, and only messages *after* it in `right` are kept.
4. **Index existing messages:** Builds a lookup map `{msg.id: index}` for `merged = left.copy()` (non-mutating!).
5. **Apply `right` in order:**
   - If the item is a **`RemoveMessage`**:
     - If `msg.id` exists in the index map, mark that slot for removal.
     - If `msg.id` does **not** exist (and isn't `REMOVE_ALL_MESSAGES`), raise **`ValueError`** (`Attempting to delete a message with an ID that doesn't exist`).
   - If the item's `id` already exists in `merged`: **replace** `merged[index]` in place (preserving conversation order!).
   - Otherwise: **append** the new message to `merged`.
6. **Return the new list** without mutating `left`.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    L["Existing: [m1: Human, m2: AI draft]"] --> AM["add_messages(left, right)"]
    R1["Update: [m2: AI final, m3: Human]"] --> AM
    AM -->|"m2 matches existing id -> replace in place"| UP["[m1: Human, m2: AI final, m3: Human]"]
    UP --> AM2["add_messages(updated, [RemoveMessage(id='m1')])"]
    AM2 -->|"m1 removed"| TR["[m2: AI final, m3: Human]"]
```

---

## 7. Important APIs, Classes, Methods & Parameters

| API / Symbol | Module | Purpose |
| :--- | :--- | :--- |
| `MessagesState` | `langgraph.graph` | Prebuilt `TypedDict` schema with `messages` configured using `add_messages`. |
| `add_messages(left, right)` | `langgraph.graph.message` | Reducer function handling append, coercion, ID upsert, and `RemoveMessage`. |
| `REMOVE_ALL_MESSAGES` | `langgraph.graph.message` | Special sentinel ID for wiping conversation history in one update. |
| `HumanMessage`, `AIMessage`, `SystemMessage`, `ToolMessage` | `langchain_core.messages` | Standard typed message classes (all accept optional `id: str`). |
| `RemoveMessage(id=...)` | `langchain_core.messages` | Instruction message telling `add_messages` which message ID to delete. |
| `InMemorySaver` | `langgraph.checkpoint.memory` | In-memory checkpointer for persisting `thread_id` chat history across turns. |

> **Current (`>=1.0.0`) vs Deprecated:** Always use `StateGraph(MessagesState)` (or a subclass of `MessagesState`). **`MessageGraph` is deprecated** and should not be used in new code.

---

## 8. Syntax & Code Explanations

### Subclassing `MessagesState` ([code/01_messages_state.py](./code/01_messages_state.py))
```python
class ChatState(MessagesState):
    turn_count: int


def simulated_bot(state: ChatState) -> dict[str, Any]:
    last_user_msg = state["messages"][-1].content
    reply = AIMessage(content=f"Echo from LangGraph: {last_user_msg}")
    return {"messages": [reply], "turn_count": state.get("turn_count", 0) + 1}
```
- `ChatState` inherits `messages: Annotated[list[AnyMessage], add_messages]` automatically.
- `simulated_bot` returns only `[reply]`, **not** `state["messages"] + [reply]`.

### Upsert & Deletion ([code/02_add_messages.py](./code/02_add_messages.py))
```python
updated = add_messages(
    existing,
    [
        AIMessage(id="m2", content="LangGraph is a stateful graph orchestration framework."),
        HumanMessage(id="m3", content="Thanks!"),
    ],
)
trimmed = add_messages(updated, [RemoveMessage(id="m1")])
```
- `m2` keeps its slot between `m1` and `m3` while its content is updated.
- `RemoveMessage(id="m1")` deletes `m1` cleanly, leaving `[m2, m3]`.

---

## 9. Step-by-Step Implementation

1. **Define state by subclassing `MessagesState`** (add domain fields like `summary: str` or `turn_count: int`).
2. **Pass message inputs cleanly** (`[HumanMessage(content="...")]` or `[("human", "...")]`).
3. **Return only new/updated/removal messages** from nodes (`{"messages": [reply]}`).
4. **Add a checkpointer (`InMemorySaver()`)** and invoke with `config={"configurable": {"thread_id": "t1"}}` for multi-turn memory.
5. **Prune old turns** once `len(state["messages"])` exceeds a threshold using `RemoveMessage(id=m.id)`.

---

## 10. Practical Example (`langgraph>=1.0.0`)

```python
from langchain_core.messages import AIMessage, HumanMessage, RemoveMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph


class ChatState(MessagesState):
    summary: str


def bot_node(state: ChatState) -> dict:
    last = state["messages"][-1].content
    return {"messages": [AIMessage(content=f"Reply: {last}")]}


def prune_node(state: ChatState) -> dict:
    # Keep only the 4 most recent messages once history grows past 6.
    if len(state["messages"]) > 6:
        to_remove = [RemoveMessage(id=m.id) for m in state["messages"][:-4] if m.id]
        return {"messages": to_remove}
    return {}


builder = StateGraph(ChatState)
builder.add_node("bot", bot_node)
builder.add_node("prune", prune_node)
builder.add_edge(START, "bot")
builder.add_edge("bot", "prune")
builder.add_edge("prune", END)

app = builder.compile(checkpointer=InMemorySaver())
config = {"configurable": {"thread_id": "demo-thread"}}
app.invoke({"messages": [HumanMessage(content="Hi!")], "summary": ""}, config=config)
```

---

## 11. Expected Output

> **Illustrative Output** (since `langgraph` is not preinstalled in this audit environment; run locally with `langgraph>=1.0.0`):

For `01_messages_state.py`:
```text
human: Hello!
ai: Echo from LangGraph: Hello!
turn_count: 1
```

For `02_add_messages.py`:
```text
=== After update + append ===
[m1] human: What is LangGraph?
[m2] ai: LangGraph is a stateful graph orchestration framework.
[m3] human: Thanks!

=== After RemoveMessage(id='m1') ===
[m2] ai: LangGraph is a stateful graph orchestration framework.
[m3] human: Thanks!
```

---

## 12. Real-World Applications

- **Multi-Turn Customer Support Agents:** Retaining coherent conversation history per `thread_id`.
- **Summarization Memory:** Periodically summarizing older turns into `summary: str` and deleting raw messages with `RemoveMessage`.
- **Human Editing / Regenerate Flows:** Replacing an AI reply in place by reusing its `id` during regeneration or HITL approval.
- **Tool-Calling Agents:** Tracking `AIMessage(tool_calls=...)` paired with `ToolMessage(tool_call_id=...)`.

---

## 13. Advantages & Limitations

### Advantages
- Eliminates duplicate message bugs via automatic UUIDs and ID-based upserts.
- Supports surgical deletions (`RemoveMessage`) and full resets (`REMOVE_ALL_MESSAGES`).
- Accepts flexible shorthand inputs (tuples, dicts, strings, `BaseMessage`).

### Limitations
- Deleting an `AIMessage` that triggered tool calls without deleting its paired `ToolMessage` (or vice versa) causes LLM API validation errors on the next turn.
- `RemoveMessage(id="unknown")` raises `ValueError`—always read IDs from actual state messages.
- Unbounded `messages` without trimming/summarization causes $O(N^2)$ token cost over $N$ turns.

---

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Forgetting/mismatching message IDs in `RemoveMessage(id=...)` | `ValueError: Attempting to delete a message with an ID that doesn't exist` | Always extract `id` directly from `state["messages"]` (`m.id`) and guard `if m.id`. |
| Returning `{"messages": state["messages"] + [reply]}` | Unnecessary work (safe only if IDs match, wasteful in `stream_mode="updates"`) | Return only `{"messages": [reply]}`; `add_messages` handles appending. |
| Deleting only half of a tool-call pair (`AIMessage` or `ToolMessage`) | Provider API error (`tool_call_id` not found / orphaned tool message) | Trim on clean turn boundaries (starting at a `HumanMessage`) or drop pairs together. |
| Using deprecated `MessageGraph` | Deprecation warnings; cannot add custom fields like `summary` | Use `StateGraph(MessagesState)` or subclass `MessagesState`. |
| Using `operator.add` for messages instead of `add_messages` | Cannot update in place or use `RemoveMessage` | Always use `add_messages` (or inherit from `MessagesState`). |

---

## 15. Best Practices

1. **Subclass `MessagesState`** instead of re-declaring `messages: Annotated[list[AnyMessage], add_messages]` in every file.
2. **Always pair trimming with summarization** when long-term context matters (`summary: str` + `RemoveMessage`).
3. **Never delete orphaned tool messages:** ensure trimmed histories remain valid for your LLM provider.
4. **Use `REMOVE_ALL_MESSAGES` for clean resets:** e.g., `[RemoveMessage(id=REMOVE_ALL_MESSAGES), HumanMessage(content="Fresh start")]`.
5. **Distinguish state pruning from prompt trimming:** `trim_messages` (temporary prompt view before calling an LLM) keeps full history in checkpoints; `RemoveMessage` permanently deletes messages from state.

---

## 16. Comparison with Related Concepts

| Mechanism | Modifies Persisted State? | Supports Upsert by ID? | Supports Deletion? | Typical Use |
| :--- | :---: | :---: | :---: | :--- |
| `operator.add` | Yes (append only) | No | No | Simple logs, non-chat lists |
| `add_messages` (`MessagesState`) | Yes | Yes | Yes (`RemoveMessage`) | Authoritative chat state |
| `trim_messages` (`langchain_core`) | No (read-time filter) | N/A | N/A | Slicing prompt window before LLM call |
| `MessageGraph` *(deprecated)* | Yes | Yes | Yes | Legacy pre-v1 graphs — avoid |

---

## 17. Key Takeaways

- `MessagesState` is the standard, extensible schema for conversational graphs (replacing `MessageGraph`).
- `add_messages` coerces inputs, assigns missing IDs, upserts matching IDs in place, and executes `RemoveMessage` deletions.
- Always derive `RemoveMessage` IDs directly from `state["messages"]` and keep tool-call pairs intact when pruning.
- Combine `RemoveMessage` with rolling summaries to prevent $O(N^2)$ token bloat.

---

## 18. Interview Questions & Answers

**Q1: Why is `add_messages` better than `operator.add` for storing chat history?**
> `add_messages` understands message semantics: it coerces tuple/dict shorthand into `BaseMessage` objects, assigns unique IDs when absent, replaces existing messages in place when IDs match (upsert), and supports deleting messages via `RemoveMessage`. `operator.add` only concatenates lists blindly.

**Q2: What happens if you return `RemoveMessage(id="does-not-exist")` in a node?**
> `add_messages` raises a `ValueError` because the target ID does not exist in the current message list (unless `id == REMOVE_ALL_MESSAGES`). Always pull IDs directly from `state["messages"]`.

**Q3: How do you clear all messages and start fresh in one node return?**
> Return `{"messages": [RemoveMessage(id=REMOVE_ALL_MESSAGES), HumanMessage(content="New topic")]}` using `REMOVE_ALL_MESSAGES` from `langgraph.graph.message`.

**Q4: What is the difference between `trim_messages` and `RemoveMessage`?**
> `trim_messages` is a read-time helper that slices a temporary list passed to the LLM without modifying persisted state checkpoints. `RemoveMessage` is a reducer instruction that permanently deletes messages from the graph's `messages` state channel.

**Q5: Why should you prefer `StateGraph(MessagesState)` over `MessageGraph`?**
> `MessageGraph` is deprecated in LangGraph `>=1.0.0` and restricts state to *only* a message list. Subclassing `MessagesState` inside `StateGraph` gives the exact same `add_messages` behavior while letting you freely add fields like `summary`, `turn_count`, or `user_id`.

**Q6: What hazard arises when pruning tool-calling agent conversations with `RemoveMessage`?**
> If you cut blindly in the middle of a tool-call exchange—removing the `AIMessage` containing `tool_calls` while keeping its corresponding `ToolMessage`—LLM providers reject the malformed history on the next call. Always cut on clean turn boundaries or remove paired messages together.

---

## 19. Official Documentation & References

- [MessagesState & `add_messages`](https://docs.langchain.com/oss/python/langgraph/graph-api#messagesstate)
- [LangGraph Add Memory](https://docs.langchain.com/oss/python/langgraph/add-memory)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
