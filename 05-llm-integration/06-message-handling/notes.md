# Notes — Message Handling

> Module: **05 — LLM Integration** | Lesson: **06 — Message Handling**

## 1. Introduction

Every multi-turn assistant or tool-calling agent in LangGraph stores its conversational backbone as a sequence of messages. If you naively use `operator.add` and keep appending forever, your graph will eventually crash with context-window errors, burn excessive tokens per turn, or violate provider ordering rules (such as sending an orphaned `ToolMessage` without its preceding `AIMessage`).

## 2. What Is the Concept

**Message Handling** covers how LangChain and LangGraph represent, merge, update, trim, delete, and summarize conversation messages:

- **Typed Message Objects:** `SystemMessage`, `HumanMessage`, `AIMessage`, `ToolMessage`, and `RemoveMessage`.
- **ID-Aware Reducer (`add_messages`):** Appends new messages, updates existing messages in place when IDs match, removes messages when given `RemoveMessage(id=...)`, and converts tuple/dict shorthands into proper message objects.
- **Non-Destructive Trimming (`trim_messages`):** Slices a message list to fit a token budget *at model-call time* without erasing checkpointed history.
- **Destructive Compaction (`RemoveMessage` + Summary):** Summarizes older turns into a compact `summary: str` field and deletes the summarized messages from state to keep checkpoints lean.

## 3. Why It Is Important

- **Context-Window Safety:** Prevents `context_length_exceeded` errors on long threads.
- **Cost & Latency Savings:** Resending 50 old turns on every single question wastes thousands of input tokens.
- **Provider Role Compliance:** OpenAI, Gemini, and Anthropic reject malformed sequences (like starting history with a `ToolMessage` or separating `AIMessage.tool_calls` from its matching `ToolMessage` responses).
- **Clean Edit/Retry UX:** Updating or removing messages by `id` enables message regeneration and human-in-the-loop edits without duplicating turns.

## 4. Core Concepts & Terminology

| Concept | Purpose |
| :--- | :--- |
| **`MessagesState`** | Built-in `TypedDict` defining `messages: Annotated[list[AnyMessage], add_messages]`. |
| **`add_messages`** | Smart reducer supporting append, overwrite-by-`id`, `RemoveMessage`, and shorthand normalization (`("user", "hi")`). |
| **`RemoveMessage(id=...)`** | Sentinel message telling `add_messages` to delete the message with that exact `id`. |
| **`REMOVE_ALL_MESSAGES`** | Special constant (`RemoveMessage(id=REMOVE_ALL_MESSAGES)`) that clears the entire message list. |
| **`trim_messages()`** | Utility slicing a list by token/message count while respecting `include_system`, `start_on`, and `end_on`. |
| **Non-destructive vs Destructive** | `trim_messages()` leaves state untouched (view-level slice); `RemoveMessage` permanently deletes from state. |

## 5. How It Works Internally

1. **ID Assignment:** `add_messages` automatically assigns a UUID `id` to every message missing one.
2. **Merge Algorithm:** When a node returns `{"messages": updates}`:
   - If `update.id` matches an existing message's `id` and `update` is a `RemoveMessage` → deletes that message from state.
   - If `update.id == REMOVE_ALL_MESSAGES` → clears all messages prior to that sentinel, keeping only messages listed after it.
   - If `update.id` matches an existing message's `id` (normal message) → replaces it in place.
   - Otherwise → appends the new message.
3. **Trimming Pass:** Calling `trim_messages(messages, max_tokens=..., token_counter=..., strategy="last", include_system=True, start_on="human")` walks backward from the newest message, preserves the leading `SystemMessage` if requested, and ensures the trimmed slice starts cleanly on a `HumanMessage` (avoiding orphaned `ToolMessage`s!).

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    START(["START"]) --> CHECK{"len(messages) > threshold?"}
    CHECK -- "Yes" --> SUM["summarize_node<br/>(Compress oldest turns into state['summary']<br/>+ return RemoveMessage for archived IDs)"]
    CHECK -- "No" --> CHAT["chat_node<br/>(Prepend SystemMessage + summary,<br/>call trim_messages() non-destructively)"]
    SUM --> CHAT
    CHAT --> END_NODE(["END"])
```

## 7. Important APIs, Classes, Methods, and Parameters

- `from langgraph.graph import MessagesState`
- `from langgraph.graph.message import add_messages, REMOVE_ALL_MESSAGES`
- `from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage, RemoveMessage, trim_messages`
- `trim_messages(messages, *, max_tokens, token_counter, strategy="last", allow_partial=False, include_system=False, start_on=None, end_on=None)`
  - `strategy="last"`: keep the most recent messages.
  - `include_system=True`: always keep leading `SystemMessage`.
  - `start_on="human"`: guarantee the kept window begins on a user turn (crucial for tool-call validity).
  - `token_counter`: pass a `BaseChatModel`, `len` (for message-count limit), or a custom `Callable[[list[BaseMessage]], int]`.

## 8. Syntax & Code Explanations

```python
from langchain_core.messages import HumanMessage, RemoveMessage, SystemMessage, trim_messages
from langgraph.graph import MessagesState

# 1. Non-destructive trim right before calling the model:
trimmed = trim_messages(
    state["messages"],
    max_tokens=1000,
    token_counter=lambda msgs: sum(max(1, len(str(m.content)) // 4) for m in msgs),
    strategy="last",
    include_system=True,
    start_on="human",
)

# 2. Destructive compaction: summarize older messages and remove them from state:
to_remove = [RemoveMessage(id=m.id) for m in state["messages"][:-2] if m.id]
# Return {"summary": updated_summary, "messages": to_remove}
```

## 9. Step-by-Step Implementation

1. Subclass `MessagesState` to add any extra fields (such as `summary: str` and `trimmed_count: int`).
2. Keep the system prompt **outside** `state["messages"]` (or keep it pinned via `include_system=True`) so trimming or summarization never deletes your instructions.
3. Call `trim_messages()` inside `chat_node` right before `model.invoke()` as a **non-destructive** safety net.
4. Add an optional `summarize_node` triggered by conditional edge when message count or token count exceeds a compaction threshold.
5. Delete summarized turns cleanly using `[RemoveMessage(id=m.id) for m in old_messages]` while preserving the latest 2–4 turns verbatim.

## 10. Practical Examples

See [code/01_message_handling.py](./code/01_message_handling.py) for an offline-runnable LangGraph example featuring:

- `add_messages` upsert-by-ID (correcting a message in place without duplicating it).
- Non-destructive `trim_messages()` preserving a `SystemMessage` and starting cleanly on a `HumanMessage`.
- Conditional `summarize_and_prune` node that archives older turns into `state["summary"]` and deletes them via `RemoveMessage(id=...)`.
- Verifying `REMOVE_ALL_MESSAGES` reset semantics directly.

## 11. Expected Output (Illustrative)

> *Note: `langgraph` is not preinstalled in this audit environment; illustrative output of running `python code/01_message_handling.py` with `langgraph>=1.0.0` and `langchain-core>=1.0.0`.*

```text
=== Message Handling Offline Demo ===
add_messages upsert check : ID preserved, content updated in place
trim_messages check       : kept system + latest human/ai turns (4 <= budget)
Compaction triggered      : archived 4 old messages into summary
Remaining state messages  : 3 (latest turn + new reply)
REMOVE_ALL_MESSAGES check : history reset cleanly
All assertions passed!
```

## 12. Real-World Applications

- **Long-Running Customer Support Threads:** Keep recent turns verbatim while summarizing resolved sub-issues.
- **Coding & Research Agents:** Prune massive intermediate `ToolMessage` payloads while preserving final findings.
- **Chat UI Message Editing:** Replace an edited user turn by returning `HumanMessage(id=existing_id, content=new_text)`.

## 13. Advantages & Limitations

### Advantages
- `add_messages` eliminates boilerplate ID deduplication and mutation bugs.
- `trim_messages` gives full auditability (old turns stay in the checkpointer while the LLM only sees the compact window).
- Rolling summarization preserves long-term facts far better than naive sliding-window dropping.

### Limitations
- Summarization itself costs an extra LLM call and can occasionally lose exact numbers, IDs, or code snippets.
- Deleting messages with `RemoveMessage` is permanent in the latest state snapshot (older checkpoints still retain prior history if time-traveling).
- Passing a `BaseChatModel` as `token_counter` can fail if the provider lacks a local tokenizer—a custom counter function is often safer and faster.

## 14. Common Mistakes & Troubleshooting

- **Using `operator.add` Instead of `add_messages`:** Breaks `RemoveMessage`, ignores duplicate IDs, and fails to normalize tuple inputs.
- **Orphaning `ToolMessage`s During Slicing:** Doing `state["messages"][-5:]` directly can cut between `AIMessage(tool_calls=...)` and its matching `ToolMessage`, causing HTTP 400 errors on OpenAI/Anthropic/Gemini.
- **Deleting the `SystemMessage`:** Passing `include_system=False` or slicing off index 0 drops core persona/safety rules.
- **Calling `RemoveMessage(id=...)` Without Checking `m.id`:** Raises an error if a manually constructed message hasn't passed through `add_messages` yet.
- **Forgetting `REMOVE_ALL_MESSAGES`:** Clearing state by returning `{"messages": []}` does NOTHING under `add_messages`! You must return `[RemoveMessage(id=REMOVE_ALL_MESSAGES)]`.

## 15. Best Practices

1. Always use `MessagesState` (or `Annotated[list[AnyMessage], add_messages]`) for message lists.
2. Keep system instructions constructed dynamically inside the node (or pinned with `include_system=True`).
3. Always set `start_on="human"` in `trim_messages()` when tool calls can exist in history.
4. Combine non-destructive `trim_messages()` (per-call safety net) with threshold-based summarization (long-term memory).
5. Use `RemoveMessage(id=REMOVE_ALL_MESSAGES)` when intentionally resetting a thread's conversation history.

## 16. Comparison with Related Concepts

| Strategy | Preserves Long-Term Facts? | Modifies State? | Extra LLM Cost? |
| :--- | :--- | :--- | :--- |
| Sliding window (`trim_messages`) | No (older turns dropped from prompt) | No (non-destructive) | Zero |
| Rolling summary + `RemoveMessage` | Yes (compressed) | Yes (deletes archived IDs) | 1 summary call per threshold |
| `operator.add` (avoid) | Yes (until context crashes) | Append-only | Unbounded growth |

## 17. Key Takeaways

- `MessagesState` + `add_messages` handles appending, updating by ID, and deleting cleanly.
- Returning `{"messages": []}` does **not** clear `add_messages` — use `RemoveMessage(id=REMOVE_ALL_MESSAGES)`.
- Prefer `trim_messages(..., strategy="last", include_system=True, start_on="human")` over manual Python list slicing.
- Use rolling summarization + `RemoveMessage` to keep long-running threads both coherent and affordable.

## 18. Interview Questions & Answers

**Q1: Why should you use `add_messages` instead of `operator.add` for conversation history in LangGraph?**
> `operator.add` only concatenates lists. `add_messages` adds automatic UUID assignment, in-place replacement when IDs match (enabling edits/retries), deletion via `RemoveMessage(id=...)` / `REMOVE_ALL_MESSAGES`, and automatic conversion of dict/tuple shorthands into `BaseMessage` objects.

**Q2: What happens if you naively slice `messages[-6:]` in a tool-calling agent?**
> You risk slicing between an `AIMessage` containing `tool_calls` and its corresponding `ToolMessage` responses. Most chat APIs reject orphaned `ToolMessage`s (or unanswered `tool_calls`) with HTTP 400 errors. `trim_messages(..., start_on="human")` avoids this cleanly.

**Q3: How do you clear all messages in a `MessagesState` graph?**
> Returning `{"messages": []}` leaves existing messages untouched because `add_messages` merges updates. You must return `{"messages": [RemoveMessage(id=REMOVE_ALL_MESSAGES)]}` (from `langgraph.graph.message`).

**Q4: Explain the difference between `trim_messages()` and `RemoveMessage`.**
> `trim_messages()` is *non-destructive*: it creates a smaller prompt view for one LLM call while preserving full history in LangGraph state/checkpoints. `RemoveMessage` is *destructive* on the current state snapshot: the `add_messages` reducer removes those message IDs from `state["messages"]`.

**Q5: Why is returning `summary` in a separate state field often better than inserting the summary as an extra `AIMessage`?**
> Separating `summary: str` from `messages` guarantees the summary is never accidentally trimmed away by `trim_messages()` and allows injecting it cleanly inside the node's `SystemMessage` right before the recent verbatim turns.

## 19. Official Documentation & References

- [LangChain Messages](https://docs.langchain.com/oss/python/langchain/messages)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
