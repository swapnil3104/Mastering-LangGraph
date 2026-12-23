# 📡 Agent Communication in LangGraph

> **Module:** `10 — Multi-Agent Systems` | **Lesson:** `06 — Agent Communication`  
> **Runtime Target:** `langgraph >= 1.0.0`, `langchain >= 1.0.0`, `python >= 3.11`  
> **Repository Path:** `10-multi-agent-systems/06-agent-communication/notes.md`

---

## 1. Introduction

Most multi-agent failures are **not** LLM intelligence failures — they are **communication failures**. When Agent A dumps 6,000 tokens of raw JSON logs into shared state, Agent B loses focus (*context rot*). When two parallel agents write to the same un-reduced key, one silently overwrites the other. When agents communicate in ambiguous free text, downstream code cannot reliably parse decisions.

This lesson covers how to engineer **clean, typed, context-isolated communication protocols** in LangGraph using shared vs. private schemas, structured message envelopes, message filtering, reducers, and `context_schema`.

---

## 2. What Is Agent Communication?

**Agent Communication** in LangGraph defines **what information moves between agents, in what shape, through which channel, and with what visibility**.

Unlike actor frameworks that pass opaque network sockets, LangGraph treats communication as **explicit state transitions** governed by four mechanisms:

1. **Shared State Channels (Blackboard):** Typed keys readable by multiple nodes; concurrent writes merge via pure **reducers**.
2. **Private / Scoped State (Context Isolation):** Internal scratchpads hidden inside node locals or compiled subgraph schemas.
3. **Structured Message Envelopes:** Typed JSON payloads (`sender`, `recipient`, `kind`, `payload`, `correlation_id`) instead of vague prose.
4. **Immutable Runtime Context (`context_schema`):** Read-only config, user metadata, tenant IDs, and shared clients injected via `Runtime[Ctx]` — never persisted in checkpoints.

---

## 3. Why It Is Important

- **Stops Context Rot:** Passing distilled facts keeps every agent inside its optimal reasoning window.
- **Dramatically Cuts Token Costs:** A 5-agent chain forwarding *full* message histories scales quadratically (`O(N²)` prompt tokens); forwarding distilled artifacts stays near linear (`O(N)`).
- **Eliminates Silent Race Conditions:** Pure reducers (`operator.add`, dict merge, dedup) prevent parallel agents from clobbering each other's messages.
- **Enables Least-Privilege Security:** Sensitive internal fields (e.g., PII tokens, raw SQL rows, internal prompts) never leak to customer-facing writer agents.

---

## 4. Core Concepts & Terminology

| Term | Definition | LangGraph Mechanism |
| :--- | :--- | :--- |
| **Shared State (Blackboard)** | Common keys read/written across nodes in a graph | `StateGraph(SharedState)` |
| **Private State** | Keys invisible outside a single node or subgraph | Node-local vars or `SubgraphState(TypedDict)` |
| **Input / Output Schema** | Explicit external boundary hiding internal working keys | `StateGraph(InternalState, input_schema=In, output_schema=Out)` |
| **Message Envelope** | Structured communication record with routing/tracing metadata | `MessageEnvelope(TypedDict)` |
| **Selective Projection / Filtering** | Showing each agent only messages relevant to its role | Helper filtering by `recipient` or `visibility` |
| **Pure Reducer** | Associative, side-effect-free merge function for concurrent updates | `Annotated[list[T], operator.add]` or custom reducer |
| **Runtime Context** | Immutable non-persisted deps shared across nodes | `StateGraph(..., context_schema=Ctx)` + `Runtime[Ctx]` |
| **Context Engineering** | Discipline of curating exact token budget seen by every agent | Write, select, compress, and isolate strategies |

---

## 5. How It Works Internally

LangGraph provides **three layers of communication boundaries**:

1. **Graph Boundary (`input_schema` / `output_schema`):** Callers supply only `input_schema` keys and receive only `output_schema` keys — internal scratchpads (`raw_docs`, `intermediate_sql`, `debug_trace`) stay encapsulated inside the graph!
2. **Per-Channel Reducers (Superstep Merge):** When two nodes run in the same superstep and both emit `{"envelopes": [env1]}` and `{"envelopes": [env2]}`, LangGraph runs the channel's reducer (`merge_envelopes`) deterministically to combine them without data loss.
3. **Role-Filtered Views:** Before invoking an agent's prompt or logic, a projection function selects only envelopes where `env["recipient"] in (agent_name, "all")` and excludes `visibility="internal_only"` items from external-facing agents.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TB
    IN["Input Schema\n(user_query only)"] --> A["Extractor Agent\n(Private raw_docs local)"]
    A -->|"Envelope(to='analyst',\nkind='facts')"| BUS[("Shared Typed Channel\n+ Dedup Reducer")]
    A -.->|"visibility='internal'"| SEC["Audit Log Only"]
    BUS -->|"Filtered View:\nto='analyst' or 'all'"| B["Analyst Agent"]
    B -->|"Envelope(to='writer',\nkind='metrics')"| BUS
    BUS -->|"Filtered View:\nto='writer' (no internal!)"| C["Writer Agent"]
    C --> OUT["Output Schema\n(final_response only)"]
```

---

## 7. Important APIs, Classes, Methods & Parameters

| API / Import | Role in Communication & Isolation |
| :--- | :--- |
| `StateGraph(State, input_schema=In, output_schema=Out)` | Hides private working keys at graph boundaries cleanly. |
| `StateGraph(State, context_schema=RunCtx)` | Injects immutable runtime metadata/clients without checkpoint bloat. |
| `from langgraph.runtime import Runtime` | Node parameter `runtime: Runtime[RunCtx]` reads `runtime.context`. |
| `Annotated[list[MessageEnvelope], custom_reducer]` | Pure reducer merging concurrent envelopes deterministically (e.g., dedup by `msg_id`). |
| `from langgraph.graph.message import add_messages` | Standard message-list reducer supporting ID-based updates and removals (`RemoveMessage`). |
| `from langchain_core.messages import RemoveMessage` | Trims noisy/old messages out of persisted chat history cleanly. |

---

## 8. Syntax & Code Explanations

### 8.1 Idempotent Deduplicating Envelope Reducer

```python
from typing import Annotated, Literal, TypedDict

class MessageEnvelope(TypedDict):
    msg_id: str
    sender: str
    recipient: str
    kind: Literal["facts", "metrics", "draft", "alert"]
    visibility: Literal["shared", "internal"]
    payload: str

def merge_envelopes(
    existing: list[MessageEnvelope],
    incoming: list[MessageEnvelope],
) -> list[MessageEnvelope]:
    """Pure, order-preserving deduplicating reducer keyed by msg_id."""
    seen = {m["msg_id"] for m in existing}
    merged = list(existing)
    for item in incoming:
        if item["msg_id"] not in seen:
            merged.append(item)
            seen.add(item["msg_id"])
    return merged
```

**Why this matters:** On retries or parallel fan-out replays, `operator.add` would duplicate an identical envelope if emitted twice; deduplicating by `msg_id` makes state updates **idempotent**!

### 8.2 Strict Role-Based View Filter

```python
def select_inbox(
    envelopes: list[MessageEnvelope],
    agent_name: str,
    allow_internal: bool = False,
) -> list[MessageEnvelope]:
    """Return only envelopes addressed to agent_name (or 'all') matching visibility."""
    return [
        env
        for env in envelopes
        if env["recipient"] in (agent_name, "all")
        and (allow_internal or env["visibility"] == "shared")
    ]
```

### 8.3 Input/Output Schema Hiding

```python
class PublicInput(TypedDict):
    query: str

class PublicOutput(TypedDict):
    final_response: str

class InternalState(TypedDict):
    query: str
    final_response: str
    secret_scratchpad: str
    envelopes: Annotated[list[MessageEnvelope], merge_envelopes]

builder = StateGraph(
    InternalState,
    input_schema=PublicInput,
    output_schema=PublicOutput,
)
```

---

## 9. Step-by-Step Implementation

1. **Choose the smallest communication mode** — structured dict for machine handoffs, distilled summary for LLM prose, full messages only when verbatim dialogue matters.
2. **Define `MessageEnvelope`** with `msg_id`, `sender`, `recipient`, `kind`, `visibility`, and `payload`.
3. **Write pure idempotent reducers** — never mutate `existing` in place.
4. **Apply `input_schema` and `output_schema`** so callers never see internal scratchpads or audit-only keys.
5. **Filter inboxes per role** — exclude `"internal"` envelopes from customer-facing agents.
6. **Keep static config/clients in `context_schema`**, not state, so checkpoints stay small and serializable.

---

## 10. Practical Examples

See [code/01_agent_communication.py](./code/01_agent_communication.py) for a complete runnable offline demo illustrating:
- `input_schema` / `output_schema` hiding internal state keys cleanly.
- Custom pure `merge_envelopes` reducer with `msg_id` deduplication.
- Role-based `select_inbox()` filtering keeping `"internal"` audit alerts completely hidden from `writer`.
- `context_schema` injection (`Runtime[AppContext]`) supplying immutable `tenant_id` without polluting output state.

---

## 11. Expected Output

Running `python 10-multi-agent-systems/06-agent-communication/code/01_agent_communication.py` with `langgraph >= 1.0.0` installed produces output similar to the following *(illustrative — `langgraph` is not preinstalled in this audit environment)*:

```text
=== Agent Communication Demo (Offline) ===
Public output keys: ['final_response']
Internal keys exposed to caller? False
Writer saw internal audit alert? False
Dedup reducer check: duplicate msg_id collapsed cleanly (4 unique kept)

Final Response:
[Tenant: acme-corp] Summary for 'Q4 renewal outlook':
Key facts: Enterprise retention at 96%; 2 accounts flagged for follow-up.
Metrics: ARR expansion +$180k projected.

All assertions passed.
```

---

## 12. Real-World Applications

- **Regulated Financial Workflows:** Compliance/audit notes tagged `visibility="internal"` stay hidden from customer-facing email drafters.
- **Multi-Tenant SaaS Copilots:** `tenant_id` and DB pool handles flow via `context_schema`, never leaking into persisted graph state or LLM prompts.
- **Distributed Research Pipelines:** Researchers emit concise `facts` envelopes with source IDs instead of dumping megabytes of scraped HTML.
- **Human-in-the-Loop Approval Desks:** Reviewers see clean `draft` + `risk_flags` envelopes without scrolling through raw agent tool traces.

---

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Prevents context rot and quadratic `O(N²)` token growth | Upfront schema design requires discipline |
| Least-privilege visibility protects sensitive internal data | Over-aggressive summarization can drop subtle nuance |
| Idempotent reducers make retries and parallel writes safe | Extra mapping helpers add slight boilerplate |

---

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| **Forwarding full `messages` history to every agent** | Exploding token bills and confused agents | Pass distilled envelopes or role-filtered projections. |
| **Mutating list/dict inside a reducer** | Weird duplicated items or broken time-travel checkpoints | Always return a *new* list/dict (`merged = list(existing)`). |
| **Using `operator.add` for retried events** | Duplicate records after a retry | Write a deduplicating reducer keyed by `msg_id`. |
| **Storing DB connections or API keys in state** | Checkpoint serialization crashes (`TypeError: not JSON serializable`) | Move static runtime deps into `context_schema` + `Runtime[Ctx]`. |
| **No `output_schema` restriction** | Internal debug fields leak directly into API responses | Always declare `output_schema` on production subgraphs and entry graphs. |

---

## 15. Best Practices

1. **Apply the Context Engineering quartet:** **Write** (structured outputs), **Select** (role inbox filtering), **Compress** (summaries / `RemoveMessage`), **Isolate** (private subgraph schemas).
2. **Make reducers pure and idempotent** — test them directly as standalone Python functions.
3. **Separate `messages` from structured `artifacts`** — prose belongs in `messages`; machine-readable decisions belong in typed fields.
4. **Always enforce `visibility` flags** for PII, compliance alerts, or internal scoring rubrics.
5. **Use `context_schema`** for tenant IDs, feature flags, and HTTP/DB clients.

---

## 16. Comparison with Related Concepts

| Communication Style | Token Cost | Precision | Best For |
| :--- | :---: | :---: | :--- |
| **Full Shared `messages`** | Highest (`O(N²)`) | Low (noisy prose) | Tiny 2-agent conversational demos |
| **Structured Envelopes + Reducers** | Low (`O(N)`) | High (typed fields) | Production multi-agent orchestration |
| **Isolated Subgraph Schemas** | Lowest | Highest | Multi-team hierarchies with noisy tools |
| **Runtime `context_schema`** | Zero LLM tokens | Exact | Tenant config, auth scope, immutable clients |

---

## 17. Key Takeaways

- Treat inter-agent communication as a **typed software contract**, not an unstructured chat room.
- Combine **`MessageEnvelope` + pure idempotent reducers + role filtering + `input_schema`/`output_schema`** to stop context rot and data leaks.
- Keep non-serializable or immutable runtime config in **`context_schema`**, never inside persisted graph state.

---

## 18. Interview Questions & Answers

1. **Q: Why does sharing a full `messages` list across 5 sequential agents scale poorly?**  
   **A:** Each agent receives the growing transcript of all prior tool calls and thoughts, causing `O(N²)` cumulative prompt token usage, higher latency, and *context rot* where irrelevant early output distracts later reasoning.

2. **Q: What is the difference between `State` and `context_schema` in LangGraph `>= 1.0.0`?**  
   **A:** `State` holds dynamic, mutable workflow data persisted across checkpoints (messages, drafts, counters). `context_schema` holds immutable per-invocation runtime dependencies (user/tenant IDs, feature flags, API clients) accessed via `Runtime[Ctx]` and intentionally excluded from persisted checkpoints.

3. **Q: How do `input_schema` and `output_schema` improve multi-agent hygiene?**  
   **A:** They define a strict public API boundary around a graph or subgraph so callers only pass required inputs and only receive final deliverables, while internal scratchpads, intermediate tool dumps, and audit fields remain encapsulated.

4. **Q: Why write a custom deduplicating reducer instead of always using `operator.add`?**  
   **A:** `operator.add` blindly appends duplicates on retry or replay. A pure deduplicating reducer keyed by `msg_id` guarantees idempotency and deterministic merges across parallel supersteps.

5. **Q: How do you prevent an internal compliance warning from leaking into a customer-facing reply?**  
   **A:** Tag compliance envelopes with `visibility="internal"` and pass the customer-facing `writer` agent only the output of `select_inbox(envelopes, "writer", allow_internal=False)`. Even better, run the writer inside an isolated subgraph that never receives internal channels.

---

## 19. Official Documentation & References

- [LangGraph Graph API (Schemas, Reducers, `context_schema`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Subgraphs (Private State & Schema Mapping)](https://docs.langchain.com/oss/python/langgraph/use-subgraphs)
- [LangChain Multi-Agent Overview](https://docs.langchain.com/oss/python/langchain/multi-agent)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
