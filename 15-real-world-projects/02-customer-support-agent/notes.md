# Notes — Customer Support Agent

> Module: **15 — Real-World Projects** | Project: **02 — Customer Support Agent**

## 1. Introduction

Customer support is one of the highest-ROI deployments for stateful AI agents, but also one of the highest-risk: mistakes touch customer money, private personal data (PII), and brand trust. A production-grade **Customer Support Agent** combines fast automated resolution for routine inquiries (policy FAQs, order status, small refunds) with deterministic guardrails and human-in-the-loop (HITL) sign-off whenever financial or policy risk exceeds safe thresholds.

## 2. Problem Statement & Scope

**Problem:** Handle incoming customer messages across multiple intents (`policy_faq`, `order_status`, `refund_request`, `unknown`), protect sensitive PII from entering traces or model prompts, enforce per-tenant refund limits, and pause high-value refunds for human manager review without losing thread state.

**In Scope:**
- Regex PII redaction (email, card-like numbers, phone numbers) before intent routing.
- Deterministic intent classification and order-ID extraction.
- Mock policy KB retrieval for FAQ questions and order lookup for status/refunds.
- `context_schema` (`SupportContext`) controlling tenant policy thresholds (`auto_refund_limit`).
- `interrupt()`-driven approval gate for refunds over `auto_refund_limit`.
- Idempotent refund execution or ticket escalation on rejection/unknown intent.

**Out of Scope (offline capstone):**
- Live CRM/Stripe webhooks, SSO authentication for manager dashboards, and real vector embeddings.

## 3. Why LangGraph Fits

- **First-Class Durable Interrupts:** `interrupt()` checkpoints the exact graph state to `InMemorySaver` (or Postgres in prod) so a human can approve hours later on a completely different worker pod.
- **Atomic Update + Routing (`Command`):** Nodes like `classify_intent` and `refund_approval_gate` simultaneously update state fields and specify `goto="..."`, eliminating redundant routing boilerplate.
- **Typed Runtime Injection (`context_schema`):** Financial thresholds belong in immutable runtime `context`, not mutable user-controlled `state`.
- **Auditability:** Every decision (`intent`, `redaction_count`, `approval_status`, `refund_tx_id`, `ticket_id`) is persisted cleanly in the checkpointed state history.

## 4. Core Concepts & State Schema Design

- **`SupportContext` (immutable `dataclass` passed via `context_schema=`):**
  - `tenant_name: str`
  - `auto_refund_limit: float` (e.g., `50.0`)
- **`SupportState` (`TypedDict`):**
  - `user_id`, `raw_message`, `sanitized_message`
  - `pii_redacted_types`: list of scrubbed PII categories (`email`, `card`, `phone`)
  - `intent`: `Literal["policy_faq", "order_status", "refund_request", "unknown"]`
  - `order_id`: extracted ID (e.g., `ORD-1002`)
  - `order_record`: mock order dict (`amount`, `status`, `refundable`)
  - `policy_answer`: retrieved FAQ answer
  - `refund_amount`: float amount requested
  - `approval_status`: `Literal["not_required", "pending", "approved", "rejected"]`
  - `reviewer`: name of human reviewer if escalated
  - `refund_tx_id`, `ticket_id`: side-effect identifiers
  - `response`: customer-facing reply
  - `audit_log`: `Annotated[list[str], operator.add]`

## 5. How It Works Internally

1. **`redact_pii`:** Masks emails, phone numbers, and 13–19 digit card numbers inside `raw_message`, populating `sanitized_message` and `pii_redacted_types`.
2. **`classify_intent`:** Uses `Command(goto=..., update=...)` to classify intent and route directly to `answer_policy`, `lookup_order`, `prepare_refund`, or `escalate_ticket`.
3. **`answer_policy`:** Performs mock keyword retrieval against the policy KB and terminates with a grounded response.
4. **`lookup_order`:** Fetches order record by `order_id` and returns shipping/status details.
5. **`prepare_refund`:** Fetches order record, checks `refundable` eligibility, and compares `amount` against `runtime.context.auto_refund_limit`.
   - If not refundable → `Command(goto="escalate_ticket")`.
   - If `amount <= auto_refund_limit` → `Command(goto="execute_refund", update={"approval_status": "not_required"})`.
   - If `amount > auto_refund_limit` → `Command(goto="refund_approval_gate", update={"approval_status": "pending"})`.
6. **`refund_approval_gate`:** Calls `interrupt(payload)` with order ID, amount, reason, and tenant limit. On resume via `Command(resume={"approved": ..., "reviewer": ...})`, the node re-executes from the top, receives the decision dict, and returns `Command(goto="execute_refund")` if approved or `Command(goto="escalate_ticket")` if rejected.
7. **`execute_refund`:** Issues an idempotent deterministic transaction ID (`REF-...`) keyed on `(order_id, amount)`—only ever reached *after* approval.
8. **`escalate_ticket`:** Creates a tracked support ticket (`TKT-...`) with full context and polite customer reply.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    START([START]) --> PII["redact_pii<br/>(Mask email, phone, card)"]
    PII --> CLS["classify_intent<br/>(Command router)"]
    CLS -->|policy_faq| FAQ["answer_policy"]
    CLS -->|order_status| ORD["lookup_order"]
    CLS -->|unknown| ESC["escalate_ticket"]
    CLS -->|refund_request| PREP["prepare_refund<br/>(Compare vs runtime limit)"]
    PREP -->|"not refundable"| ESC
    PREP -->|"<= auto_refund_limit"| EXEC["execute_refund<br/>(Idempotent tx ID)"]
    PREP -->|"> auto_refund_limit"| GATE["refund_approval_gate<br/>(interrupt() HITL)"]
    GATE -->|"resume: approved=True"| EXEC
    GATE -->|"resume: approved=False"| ESC
    FAQ --> END([END])
    ORD --> END
    EXEC --> END
    ESC --> END
```

## 7. Important APIs, Classes, Methods, and Parameters

| API | Module | Role in This Project |
| :--- | :--- | :--- |
| `StateGraph(SupportState, context_schema=SupportContext)` | `langgraph.graph` | Declares state schema and immutable runtime context type |
| `Runtime[SupportContext]` | `langgraph.runtime` | Passed to nodes to access `runtime.context.auto_refund_limit` |
| `Command(goto=..., update=...)` | `langgraph.types` | Atomic state update + dynamic next-node routing |
| `Command(resume=...)` | `langgraph.types` | Supplies the human decision to resume an interrupted thread |
| `interrupt(value)` | `langgraph.types` | Suspends execution, persists checkpoint, surfaces payload in `__interrupt__` |
| `InMemorySaver` | `langgraph.checkpoint.memory` | Stores thread checkpoints required for `interrupt()` / resume |

## 8. Syntax & Code Explanations

**`interrupt()` inside a gated node:**
```python
def refund_approval_gate(state: SupportState, runtime: Runtime[SupportContext]) -> Command:
    decision = interrupt({
        "type": "refund_approval",
        "order_id": state["order_id"],
        "amount": state["refund_amount"],
        "limit": runtime.context.auto_refund_limit,
    })
    if decision.get("approved"):
        return Command(goto="execute_refund", update={"approval_status": "approved", "reviewer": decision["reviewer"]})
    return Command(goto="escalate_ticket", update={"approval_status": "rejected", "reviewer": decision["reviewer"]})
```
**Critical detail:** When resumed, LangGraph re-runs `refund_approval_gate` from its first line. Because no payment API call happens inside `refund_approval_gate` (it is isolated in `execute_refund`), resuming is completely safe and never double-charges or double-refunds.

## 9. Step-by-Step Implementation

1. Define `SupportContext` dataclass and `SupportState` TypedDict.
2. Create mock `ORDERS` and `POLICY_KB` dictionaries.
3. Implement `redact_pii` using compiled regex patterns for emails, credit cards, and phone numbers.
4. Implement `classify_intent` returning `Command` with type-hinted `Literal[...]` destinations so LangGraph knows all valid outgoing edges.
5. Implement `answer_policy`, `lookup_order`, and `prepare_refund` (reading `runtime.context.auto_refund_limit`).
6. Implement `refund_approval_gate` using `interrupt()` and returning `Command`.
7. Implement `execute_refund` (idempotent SHA-256-derived tx ID) and `escalate_ticket`.
8. Compile with `InMemorySaver()`, run three test scenarios (auto-refund, approved HITL refund, rejected HITL refund), and assert outcomes.

## 10. Practical Architecture Code (`langgraph>=1.0.0`)

See the full runnable script in [code/01_customer_support_agent.py](./code/01_customer_support_agent.py). It exercises:
1. Low-value refund (`$35.00`) with embedded PII → PII masked, auto-approved without interruption.
2. High-value refund (`$120.00`) → pauses with `__interrupt__`, resumes with manager approval, issues deterministic `REF-...` ID.
3. High-value refund (`$120.00`) → pauses, resumes with manager rejection, escalates cleanly to `TKT-...` without issuing a refund.

## 11. Expected Output

> **Note:** `langgraph` is not preinstalled in this audit environment; output below is **illustrative** of running `code/01_customer_support_agent.py` with `langgraph>=1.0.0`.

```text
[Scenario 1] Auto-refund: status=not_required tx=REF-7B3A91C0 pii=['email', 'card']
[Scenario 2] Interrupted payload: {'type': 'refund_approval', 'order_id': 'ORD-1002', 'amount': 120.0, 'limit': 50.0, 'tenant': 'AcmeShop'}
[Scenario 2] After approval: status=approved reviewer=alice.mgr tx=REF-4E21F9A2
[Scenario 3] After rejection: status=rejected reviewer=bob.mgr ticket=TKT-ORD-1002 tx=None
All assertions passed.
```

## 12. Real-World Production Deployment Considerations

- **Durable Storage:** Use `PostgresSaver` with row-level encryption and automated TTL cleanup for PII-bearing checkpoints.
- **Keep Raw PII Out of State:** In strict compliance environments (PCI/GDPR), scrub PII at the API gateway *before* `graph.invoke()`, rather than persisting `raw_message` in the checkpointer at all.
- **Idempotency Keys:** Pass a deterministic idempotency key (derived from `thread_id + order_id + action`) to Stripe/payment APIs so retries never duplicate refunds.
- **Approval Queue Integration:** When `__interrupt__` is returned, emit a webhook/event to Slack, Zendesk, or an internal admin console; validate reviewer RBAC before calling `Command(resume=...)`.
- **SLA Timeouts:** Run a scheduled job to detect threads sitting in `approval_status="pending"` past SLA and auto-escalate to a backup queue.

## 13. Advantages & Limitations

**Advantages:**
- Clean separation of automated handling, policy configuration (`context_schema`), and human approval (`interrupt()`).
- Exact audit trail linking PII redaction, reviewer identity, and transaction IDs.
- Zero risk of double-executing side effects across `interrupt()` resumes.

**Limitations:**
- Regex PII redaction can miss unstructured names or addresses; production systems pair regex with NER detectors (e.g., Presidio).
- Single-turn classification handles one primary intent per message; compound requests (*"check ORD-1001 and refund ORD-1002"*) require multi-intent decomposition.

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Putting Stripe refund API call before `interrupt()` | Customer gets refunded twice on resume | Isolate side effects in a downstream node after `interrupt()` |
| Compiling without a checkpointer when using `interrupt()` | Runtime error / cannot resume | Always compile with `InMemorySaver()` (dev) or `PostgresSaver` (prod) |
| Storing `auto_refund_limit` inside user-editable state | Risk of prompt/payload tampering | Inject via immutable `context_schema` + `Runtime` |
| Missing return type annotation on `Command[Literal[...]]` | Visualization (`draw_mermaid`) misses edges | Annotate node return type with `Command[Literal["node_a", "node_b"]]` |
| Reusing the same `thread_id` across independent tickets | State leaks between customers | Assign a unique `thread_id` per ticket/conversation |

## 15. Best Practices

- Never let an LLM decide whether a refund limit applies—enforce financial thresholds in plain Python.
- Return structured, minimal payloads in `interrupt({...})` so human review UIs render crisp approval cards.
- Add `Command[Literal[...]]` type hints so LangGraph Studio and Mermaid exports accurately draw all dynamic transitions.
- Log `pii_redacted_types` (never the raw values) to telemetry.

## 16. Comparison with Alternative Designs

| Dimension | Prompt-Only Bot | ReAct Agent w/ Tool Confirm | This LangGraph Design |
| :--- | :--- | :--- | :--- |
| Refund threshold enforcement | Weak (prompted) | Tool-level or prompted | Deterministic Python + `context_schema` |
| PII protection | Often overlooked | Manual | Dedicated pre-routing node |
| Multi-hour human approval | Not supported | Hard to persist cleanly | Native durable `interrupt()` + checkpointer |
| Auditability | Low | Trace-dependent | Typed state + `audit_log` reducer |

## 17. Key Takeaways

- Treat financial limits, eligibility checks, and PII redaction as deterministic graph logic—not LLM suggestions.
- Use `context_schema` + `Runtime` for immutable tenant configuration.
- Always isolate irreversible side effects in a dedicated node *after* `interrupt()` returns.

## 18. Interview Questions & Answers

**Q1. Why shouldn't you execute `refund_api.charge()` inside the same node *before* calling `interrupt()`?**
When LangGraph resumes from `interrupt()`, it re-executes that node from its beginning so all local variables before `interrupt()` are rebuilt. Any non-idempotent side effect before `interrupt()` runs twice! Place side effects in a separate downstream node or after `interrupt()` returns, protected by an idempotency key.

**Q2. How do `context_schema` and `State` differ, and why put `auto_refund_limit` in `context_schema`?**
`State` holds evolving, checkpointed conversation/workflow data. `context_schema` holds immutable per-invocation dependencies and configuration (DB clients, tenant IDs, policy limits) that are injected via `runtime.context` and never serialized into checkpoints or modified by nodes/LLMs.

**Q3. How would you prevent a customer from bypassing the $50 limit using prompt injection?**
Because `classify_intent` only routes to `prepare_refund` and `prepare_refund` pulls the authoritative order amount from the backend `ORDERS` store (not the user's message) and compares it against `runtime.context.auto_refund_limit`, prompt injection cannot alter the threshold or forge the order amount.

**Q4. In production, how does a separate manager approval web service resume the graph?**
The frontend submits `{thread_id, approved, reviewer}` to an authenticated admin endpoint. That endpoint loads the same compiled graph connected to the shared `PostgresSaver` and invokes `graph.invoke(Command(resume={"approved": True, "reviewer": "alice"}), config={"configurable": {"thread_id": thread_id}})`.

**Q5. When would you use `Command(goto=...)` vs. `add_conditional_edges(...)`?**
Use `Command` when the same node must both compute a state update and choose the next destination (like `classify_intent` or `refund_approval_gate`). Use `add_conditional_edges` when you prefer keeping routing logic strictly decoupled from node business logic for easier static readability.

**Q6. What compliance issue occurs if `raw_message` stays inside `SupportState`?**
Because LangGraph persists full state snapshots into the checkpointer, `raw_message` containing raw credit cards or SSNs would be stored at rest in Postgres checkpoints. In PCI/HIPAA/GDPR environments, redact *before* calling `graph.invoke()` and store only `sanitized_message` in state.

## 19. Official Documentation & References

- [LangGraph Interrupts (HITL)](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [Use the Graph API (`Command`, `context_schema`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Persistence & Checkpointers](https://docs.langchain.com/oss/python/langgraph/persistence)
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)
