# Notes — Conversation History

> Module: **08 — Memory & Persistence** | Topic: **08 — Conversation History**

## 1. Introduction

Checkpointers diligently record every message in a thread—which is wonderful until a power user hits turn 80. Without **conversation history management**, prompts overflow the model's context window, latency and token costs explode, and "lost-in-the-middle" degradation hurts answer quality.

## 2. What Is the Concept?

LangGraph offers three complementary techniques for managing growing message lists:

1. **Trimming (`trim_messages`):** *Non-destructive* view-time slicing right before calling the LLM. Full history stays in checkpoints while the model sees only recent tokens (plus system prompt).
2. **Deleting (`RemoveMessage` / `REMOVE_ALL_MESSAGES`):** *State-level* removal handled by the `add_messages` reducer. Shrinks active thread state directly while older snapshots remain in checkpoint history (if needed for audit).
3. **Rolling Summarization:** Periodically compresses older turns into a concise `summary: str` channel, then emits `RemoveMessage(id=...)` for the compacted turns so both context size *and* active state remain bounded.

## 3. Why It Is Important

- **Prevents context overflow errors:** Enforces hard token caps before invoking the model.
- **Controls cost & latency:** Keeps per-turn prompt size predictable even on 100-turn sessions.
- **Preserves key facts:** Rolling summarization retains early requirements/decisions without paying full verbatim token cost.
- **Protects API validity:** Proper trimming prevents orphaned `ToolMessage` records that LLM providers reject with HTTP 400 errors.

## 4. Core Concepts & Terminology

| Term | Description |
| :--- | :--- |
| **`trim_messages`** | Utility in `langchain_core.messages` that slices messages to fit `max_tokens` while respecting turn boundaries. |
| **`RemoveMessage(id=...)`** | Special message instruction telling `add_messages` to delete the message with matching `id`. |
| **`REMOVE_ALL_MESSAGES`** | Sentinel constant from `langgraph.graph.message` that deletes *every* message in state. |
| **Rolling Summary** | Extra `summary: str` field on a `MessagesState` subclass updated incrementally as older turns are pruned. |
| **Orphaned ToolMessage** | A `ToolMessage` whose preceding `AIMessage(tool_calls=[...])` was sliced away—causes provider API errors. |

## 5. How It Works Internally

- **Trimming:** Inside your LLM node, `trim_messages()` computes token counts using `token_counter` (an LLM, `count_tokens_approximately`, or custom callable), keeps `SystemMessage` if `include_system=True`, walks backward when `strategy="last"`, and ensures valid starting roles when `start_on="human"`. Nothing is removed from the checkpoint!
- **Deleting:** When a node or `update_state()` returns `{"messages": [RemoveMessage(id=m.id), ...]}`, the `add_messages` reducer filters out matching IDs before committing the next checkpoint.
- **Full reset:** Passing `[RemoveMessage(id=REMOVE_ALL_MESSAGES)]` empties the `messages` channel cleanly while keeping the thread itself intact.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S["START"] --> R["respond_node<br/>inject summary + trim_messages()"]
    R --> D{"len(messages) ><br/>MAX_MESSAGES?"}
    D -->|No| E["END"]
    D -->|Yes| C["summarize_and_prune<br/>fold old turns into summary<br/>emit RemoveMessage(id=...)"]
    C --> E
```

## 7. Important APIs, Classes, Methods & Parameters

| API / Symbol | Import Path | Key Parameters |
| :--- | :--- | :--- |
| `trim_messages` | `langchain_core.messages` | `max_tokens`, `strategy="last"`, `token_counter`, `include_system=True`, `allow_partial=False`, `start_on="human"` |
| `RemoveMessage` | `langchain_core.messages` | `id=<message_id>` (or `REMOVE_ALL_MESSAGES`) |
| `REMOVE_ALL_MESSAGES` | `langgraph.graph.message` | Sentinel string instructing `add_messages` to wipe all messages |
| `count_tokens_approximately` | `langchain_core.messages.utils` | Fast offline approximate token counter (no model call needed) |
| `MessagesState` | `langgraph.graph` | Base class extended with `summary: str` |

## 8. Syntax & Code Explanations

```python
from langchain_core.messages import RemoveMessage, SystemMessage, trim_messages
from langgraph.graph.message import REMOVE_ALL_MESSAGES

# 1. View-time trimming before calling LLM (keeps full checkpoint history)
trimmed = trim_messages(
    [SystemMessage(content=f"Summary: {state.get('summary', '')}"), *state["messages"]],
    max_tokens=40,
    strategy="last",
    token_counter=estimate_tokens,
    include_system=True,
    allow_partial=False,
    start_on="human",
)

# 2. Permanent active-state compaction (after summarizing older messages)
deletions = [RemoveMessage(id=m.id) for m in old_messages if m.id is not None]

# 3. Full conversation reset
graph.update_state(config, {"messages": [RemoveMessage(id=REMOVE_ALL_MESSAGES)], "summary": ""})
```

Notice the critical guard `if m.id is not None`: `add_messages` assigns IDs automatically on messages stored in state, and checking for `None` keeps type checkers happy.

## 9. Step-by-Step Implementation

1. Subclass `MessagesState` to add `summary: str`.
2. In `respond_node`, prepend a `SystemMessage` containing `state["summary"]` (if non-empty) and run `trim_messages()` before producing the reply.
3. Add a conditional edge after `respond_node` checking whether `len(state["messages"])` exceeds your threshold (e.g., `6`).
4. In `summarize_and_prune`, slice older turns (`state["messages"][:-KEEP_RECENT]`), append their summary to `state["summary"]`, and return `RemoveMessage` objects for those older turns.
5. Demonstrate resetting the entire conversation via `update_state(config, {"messages": [RemoveMessage(id=REMOVE_ALL_MESSAGES)], "summary": ""})`.

## 10. Practical Example

See [`code/01_conversation_history.py`](./code/01_conversation_history.py). It runs a 4-turn offline study chat using a deterministic word-based token estimator, automatically triggers `summarize_and_prune` once history exceeds 6 messages (preserving the most recent 2 and folding earlier turns into `summary`), and resets the thread cleanly with `REMOVE_ALL_MESSAGES`.

## 11. Expected Output

> **Note (Illustrative Output):** `langgraph` is not preinstalled in this audit environment; output below illustrates execution under `langgraph>=1.0.0`.

```text
After turn 1: kept=2 msgs, summary_len=0
After turn 2: kept=4 msgs, summary_len=0
After turn 3: kept=6 msgs, summary_len=0
After turn 4: kept=2 msgs, summary_len=192
Conversation history assertions passed.
```

## 12. Real-World Applications

- **Long-lived customer support chats** retaining core ticket facts while staying under strict token budgets.
- **Coding / research copilots** keeping recent tool iterations verbatim while summarizing earlier exploration steps.
- **Voice / real-time assistants** minimizing TTFT (time to first token) by capping prompt history.
- **Shared UI "Clear Chat" buttons** resetting thread messages cleanly via `REMOVE_ALL_MESSAGES`.

## 13. Advantages & Limitations

**Advantages**
- Predictable prompt token ceiling regardless of session length.
- `trim_messages` preserves full auditability in checkpoints.
- Rolling summarization balances cost savings with long-horizon recall.

**Limitations**
- Summarization is lossy—exact numbers, IDs, or quotes can be dropped unless saved to structured state or a `Store`.
- Running an LLM summarizer synchronously after a turn adds latency (consider streaming first or running compaction off-path).
- Naive slicing without respecting `tool_calls` / `ToolMessage` boundaries breaks provider APIs.

## 14. Common Mistakes & Troubleshooting

- **Writing `state["messages"] = state["messages"][-2:]` inside a node:** Because `add_messages` *appends* by ID, returning the last 2 messages does **nothing** to delete older ones! Always emit `RemoveMessage(id=...)` (or `REMOVE_ALL_MESSAGES`).
- **Slicing between an `AIMessage(tool_calls=...)` and its `ToolMessage`:** Causes strict provider validation errors—always cut on a `HumanMessage` boundary (`start_on="human"`).
- **Forgetting `include_system=True`:** Drops your system prompt or rolling summary when trimming.
- **Expecting `RemoveMessage` to erase historical checkpoints:** It updates the *current* checkpoint; older snapshots still hold previous messages unless you run `checkpointer.delete_thread()`.

## 15. Best Practices

- Use **`trim_messages`** first (simple, lossless, zero LLM cost); add **rolling summarization + `RemoveMessage`** once conversations routinely exceed your target budget.
- Keep `KEEP_RECENT_MESSAGES` large enough to preserve multi-turn coherence and complete tool-call cycles.
- Store critical exact entities (order IDs, names, dates) in dedicated structured state fields or a long-term `Store` rather than relying solely on prose summaries.
- Always guard `RemoveMessage` targets with `if m.id is not None`.

## 16. Comparison with Related Concepts

| Strategy | Modifies Active State? | Preserves Exact Old Text? | Extra LLM Call? | Best For |
| :--- | :--- | :--- | :--- | :--- |
| **`trim_messages`** | No (view-time only) | Yes (in checkpoint) | No | Fast default token cap |
| **`RemoveMessage`** | Yes | No in head (still in old snapshots) | No | Explicit pruning / reset |
| **Rolling Summary + `RemoveMessage`** | Yes | No (lossy summary) | Yes (periodic) | Long 50+ turn chats |
| **Long-Term `Store`** | Separate DB | Selected facts | Optional | Cross-thread memory |

## 17. Key Takeaways

- Never try to delete messages from `add_messages` by returning a sliced list—use **`RemoveMessage(id=...)`** or **`REMOVE_ALL_MESSAGES`**.
- Combine `trim_messages(..., include_system=True, start_on="human")` with a `summary` field for safe, bounded prompts.
- Always keep `AIMessage(tool_calls=...)` paired with its corresponding `ToolMessage` responses when pruning.
- Store exact critical values in structured state or `Store` because summarization is inherently lossy.

## 18. Interview Questions & Answers

1. **Q: Why does returning `{"messages": state["messages"][-4:]}` fail to shrink `MessagesState`?**  
   **A:** `MessagesState` uses the `add_messages` reducer, which merges incoming messages by ID (appending/updating). To delete older messages, you must return `RemoveMessage(id=...)` entries or `RemoveMessage(id=REMOVE_ALL_MESSAGES)`.

2. **Q: What is the difference between `trim_messages` and `RemoveMessage`?**  
   **A:** `trim_messages` slices the prompt *only for the current LLM call* without modifying persisted state. `RemoveMessage` deletes messages from the graph's active checkpointed state channel.

3. **Q: Why does `start_on="human"` matter when calling `trim_messages(..., strategy="last")`?**  
   **A:** It guarantees the trimmed list starts cleanly on a user message rather than an orphaned `ToolMessage` or mid-cycle `AIMessage`, preventing provider schema errors.

4. **Q: Does `RemoveMessage(id=REMOVE_ALL_MESSAGES)` delete past checkpoint snapshots in `get_state_history()`?**  
   **A:** No. Checkpoints are immutable. It creates a new checkpoint whose `messages` list is empty; to purge historical snapshots entirely, call `checkpointer.delete_thread(thread_id)`.

5. **Q: When would you store extracted facts in a `Store` instead of relying purely on rolling summarization?**  
   **A:** Whenever facts must remain exact (IDs, allergies, preferences) without lossy compression, or must carry over into *new* threads.

## 19. Official Documentation & References

- [LangGraph Add Memory Guide](https://docs.langchain.com/oss/python/langgraph/add-memory)
- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)
