# Notes — Context Management

> Module: **12 — Advanced LangGraph** | Subtopic: **04 — Context Management**

---

## 1. Introduction

Every turn of a multi-step agent adds messages, tool outputs, and retrieved snippets to graph state. Left unchecked, context grows linearly (or quadratically across repeated LLM calls), causing three production failures: **context window overflow**, **runaway token bills**, and **attention dilution** where critical instructions get buried under stale tool logs. Context management treats the LLM context window as a scarce cache rather than an append-only dump.

## 2. What Is the Concept

**Context management** is the set of graph patterns that control *what information enters the model's prompt* on each turn while keeping durable conversation records intact:

1. **Trimming / Sliding Window:** Retain only the last `k` turns (or messages within a token budget) plus pinned system instructions.
2. **Rolling Summarization (Compaction):** When history crosses a threshold, fold older messages into a compact `summary` string and prune the originals from active context.
3. **Structured Extraction / Memory Offloading:** Distill durable facts into structured slots or a long-term `BaseStore`, keeping message lists short.
4. **Context Isolation:** Execute verbose sub-tasks (e.g., web scraping, SQL retries) in isolated state/subgraphs and return only the synthesized answer to the parent context.

## 3. Why It Is Important

- **Cost & Latency Control:** Input tokens dominate multi-turn agent bills; trimming stale tool payloads routinely cuts cost by 50–80%.
- **Higher Accuracy:** Removing contradictory intermediate drafts and giant JSON blobs lets the model attend sharply to current instructions and verified facts.
- **Hard Reliability Guarantees:** Budget checks before every LLM node prevent sudden `context_length_exceeded` crashes mid-workflow.
- **Compliance & Observability:** Decoupling working context from an append-only audit log lets you compress prompts *without* destroying compliance history.

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **Token Budget** | Maximum tokens allocated to the prompt (e.g., system + summary + recent turns + tool reserve). |
| **Sliding Window** | Keeping the most recent `N` turns/messages while evicting oldest entries first. |
| **Compaction / Summarization** | Condensing evicted older messages into a rolling `summary` field before dropping them from active context. |
| **Message Integrity** | Ensuring an assistant tool call is never separated from its corresponding tool response when trimming. |
| **Working Context vs. Audit History** | Working context is trimmed for the LLM; audit history stays persisted for debugging/compliance. |
| **`Overwrite`** | `langgraph.types.Overwrite(new_list)` bypasses an `operator.add` or `add_messages` reducer to replace a list atomically during compaction. |
| **Context Isolation** | Containing noisy intermediate reasoning inside a subgraph or private state key. |

## 5. How It Works Internally

In LangGraph, context management happens in **two distinct places**:

- **Non-destructive (View-Time) Trimming:** The graph state stores the full message history, while a helper runs *right inside the LLM node* to build a trimmed prompt slice (`[system, summary, *recent_within_budget]`). Nothing is deleted from checkpoints, so time travel and audit views stay intact—at the cost of larger checkpoints.
- **Destructive (State-Level) Compaction:** A dedicated `compact_context` node triggers when `estimated_tokens > threshold`. It folds older messages into `summary`, builds a pruned `working_messages` list, and returns `{"summary": new_summary, "working_messages": Overwrite(pruned)}`. Because `Overwrite` bypasses the channel reducer, the active working list genuinely shrinks in subsequent checkpoints.

> **LangGraph `>=1.0.0` Note:** When managing `Annotated[list[...], operator.add]` or custom append reducers, wrapping the replacement value in `Overwrite(...)` avoids fragile sentinel-removal hacks. (When using LangChain's `add_messages` reducer specifically, `RemoveMessage(id=...)` is also supported.)

## 6. Architecture & Execution Flow

```mermaid
flowchart TB
    IN(["New Turn / Messages"]) --> INGEST["ingest_turn\n(append to working & increment audit_count)"]
    INGEST --> MEASURE{"Estimated Tokens\n> compact_threshold?"}
    MEASURE -- Yes --> COMPACT["compact_context\nSummarize older turns\nApply Overwrite(recent)"]
    MEASURE -- No --> PACK["build_prompt_view\nPin system + summary + recent turns"]
    COMPACT --> PACK
    PACK --> MODEL["reason_node\n(runs on strictly bounded context)"]
    MODEL --> OUT(["END / Next Turn"])
```

## 7. Important APIs, Classes, Methods & Parameters

- **`from langgraph.types import Overwrite`**: Wraps a value to replace a reducer-backed channel instead of merging into it (`{"messages": Overwrite(kept)}`).
- **Conditional Edge Threshold Check**: `def needs_compaction(state) -> Literal["compact", "pack"]:` routes only when tokens or turn count exceed budget.
- **`builder.add_node("compact", compact_node)`**: Dedicated compaction step so summarization is checkpointed cleanly before the model runs.
- **`trim_messages` / `add_messages` (optional LangChain ecosystem)**: When using `langchain_core.messages`, `trim_messages(..., max_tokens=..., strategy="last", include_system=True)` and `RemoveMessage(id=...)` complement graph-level compaction.
- **`StateGraph(InternalState, input_schema=..., output_schema=...)`**: Enforces context isolation by preventing internal scratchpads from leaking across graph boundaries.

## 8. Syntax & Code Explanations

```python
from typing import Annotated, TypedDict
import operator
from langgraph.types import Overwrite

class ContextState(TypedDict):
    system_prompt: str
    summary: str
    working_messages: Annotated[list[dict[str, str]], operator.add]
    audit_log: Annotated[list[dict[str, str]], operator.add]
    token_budget: int
    prompt_view: list[dict[str, str]]

def compact_context(state: ContextState) -> dict[str, object]:
    keep_last = 2
    msgs = state["working_messages"]
    evicted = msgs[:-keep_last]
    kept = msgs[-keep_last:]

    digest = "; ".join(f"{m['role']}: {m['content']}" for m in evicted)
    merged_summary = f"{state['summary']} | {digest}".strip(" |")

    # Overwrite bypasses operator.add so working_messages actually shrinks
    return {
        "summary": merged_summary,
        "working_messages": Overwrite(kept),
    }
```

- Notice `audit_log` is *not* overwritten: it preserves every historical message independently of `working_messages`.
- `working_messages: Overwrite(kept)` replaces the append-only working list cleanly in one barrier update.

## 9. Step-by-Step Implementation

1. Define an explicit token estimator function (conservative heuristic offline, model-specific tokenizer in production).
2. Split state into `system_prompt`, `summary`, `working_messages` (compacted), and optional `audit_log` (append-only or external database).
3. Reserve explicit token headroom for output completion, tool definitions, and system instructions before packing history.
4. Implement a conditional gate (`needs_compaction`) routing to `compact_context` when `working_tokens > compact_threshold`.
5. Ensure eviction boundaries respect **turn/tool-pair integrity** (never drop an assistant tool call while keeping its orphaned tool response).
6. In `build_prompt_view`, always place `system_prompt` first, `summary` second, and newest-fitting `working_messages` last.

## 10. Practical Examples

See the complete offline runnable script at [`code/01_context_management.py`](./code/01_context_management.py), which demonstrates:

1. Appending multi-turn messages (including tool call/result pairs).
2. Triggering **rolling summarization** once estimated tokens exceed a budget threshold.
3. Shrinking `working_messages` atomically with **`Overwrite`** while preserving the full `audit_log`.
4. Packing a strictly bounded `prompt_view` keeping `system` + `summary` + intact recent turn groups.

## 11. Expected Output

> **Note:** Output below is **illustrative** (`langgraph` is not preinstalled in this audit environment).

```text
=== Context Management Demo ===
Audit log count (preserved): 7
Working messages (compacted): 3
Summary: user: My name is Asha and I use Postgres. | assistant: Noted Postgres stack. | user: Show query latency. | tool: avg_ms=142
Prompt view roles: ['system', 'summary', 'user', 'assistant', 'user']
Prompt estimated tokens: 56 / budget 80
All context management assertions passed.
```

## 12. Real-World Applications

- **Customer Support Chatbots:** Keep multi-day conversations responsive by summarizing resolved sub-issues while retaining recent messages verbatim.
- **Coding & Research Agents:** Compact large file diffs and search dumps into bullet summaries before moving to the next planning turn.
- **Financial & Legal Assistants:** Maintain an immutable audit table externally while sending strictly curated, budgeted windows to the LLM.
- **Voice & Low-Latency Copilots:** Strict token budgets keep time-to-first-token predictable under tight SLA targets.

## 13. Advantages & Limitations

**Advantages**
- Eliminates context-overflow failures and caps per-turn token spend deterministically.
- Improves model focus by evicting stale noise and pinning critical instructions.
- Separates operational efficiency (working context) from regulatory traceability (audit log).

**Limitations**
- Lossy summarization can subtly distort exact numbers, IDs, or quotes unless stored in structured state slots.
- Summarization itself adds one extra LLM call (and latency) when triggered.
- Naive message-count slicing breaks tool-calling protocols if tool calls and responses are split.

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Dropping a tool response without its parent tool call (or vice versa) | LLM provider rejects request with `400 invalid message sequence` | Group messages into atomic units (e.g., `(assistant_tool_call, tool_result)`) before trimming. |
| Summarizing *every* turn instead of above a high-water mark | Unnecessary latency, cost, and compounding summarization drift | Trigger compaction only above a threshold (e.g., 70% of budget) and compact down to ~40%. |
| Returning `{"working_messages": kept}` on an `operator.add` key | Duplicates messages instead of shrinking the list | Wrap in `Overwrite(kept)` (or use `RemoveMessage` with `add_messages`). |
| Storing exact IDs/URLs only inside rolling prose summaries | Numbers/UUIDs get paraphrased or dropped | Keep critical structured facts in dedicated state keys (`account_id`, `filters`). |
| Forgetting to budget system prompt and tool schemas | Still overflows model limit despite trimming messages | Subtract system, summary, tools, and output reserve from total context window first. |

## 15. Best Practices

- **Use hysteresis (high-water / low-water marks):** Compact at e.g. 75% budget down to 40% so compaction runs infrequently and preserves prompt caching.
- **Prefer view-time trimming first**, adding state-level compaction (`Overwrite`) when checkpoints themselves grow too large.
- **Keep critical facts structured** outside free-text summaries.
- **Protect atomic tool exchanges** when computing eviction cuts.
- **Isolate noisy work in subgraphs** returning only distilled findings.

## 16. Comparison with Related Concepts

| Strategy | Preserves Exact Verbatim? | Reduces Checkpoint Size? | Extra LLM Call? | Best Use Case |
| :--- | :---: | :---: | :---: | :--- |
| View-time sliding window | Recent only | No | No | Short chats, quick prototyping |
| State-level compaction (`Overwrite`) | Summary + recent | **Yes** | Yes (periodic) | Long-running multi-turn agents |
| Structured slot extraction | Exact key facts | **Yes** | Optional | Forms, triage, orders, coding state |
| Subgraph isolation | Parent sees summary only | **Yes** (parent) | No | Deep research, SQL/RAG tool loops |

## 17. Key Takeaways

1. Treat LLM context as a **bounded working cache**, distinct from durable audit history.
2. Always budget **system prompt + summary + tools + recent turns + output reserve** together.
3. Never split an assistant tool call from its corresponding tool response when evicting messages.
4. Use `Overwrite(...)` from `langgraph.types` to shrink reducer-backed working message lists atomically.
5. Keep exact identifiers and constraints in structured state fields, not lossy summaries.

## 18. Interview Questions & Answers

1. **Q: What is the difference between view-time trimming and state-level compaction?**
   **A:** View-time trimming keeps full history in checkpoints and slices it only when building the LLM prompt—preserving full replayability at higher checkpoint size. State-level compaction rewrites the working message list (e.g., using `Overwrite`) and folds older turns into a summary, shrinking both prompt and checkpoint size.

2. **Q: Why does hysteresis (high-water vs. low-water mark) matter for rolling summarization?**
   **A:** Summarizing at 75% down to 40% prevents running an extra summarization call on *every* turn and keeps the prompt prefix stable across multiple consecutive turns, improving provider prompt-cache hit rates.

3. **Q: How can naive sliding-window trimming break tool-calling agents?**
   **A:** If the slice boundary lands between an assistant's `tool_call` message and its `tool` response, LLM APIs reject the orphaned message with a schema error. Always trim in atomic turn/tool-call groups.

4. **Q: How do you overwrite an `Annotated[list[dict], operator.add]` channel in LangGraph `>=1.0.0`?**
   **A:** Return `{"working_messages": Overwrite(new_list)}` using `from langgraph.types import Overwrite`, which bypasses the reducer for that update and replaces the stored list cleanly.

5. **Q: What information should never live *only* inside a rolling prose summary?**
   **A:** Exact UUIDs, numerical thresholds, user permissions, active constraints, and policy invariants. Store those in typed structured state keys or an external `BaseStore` so lossy summarization cannot corrupt them.

## 19. Official Documentation & References

- [Use Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
