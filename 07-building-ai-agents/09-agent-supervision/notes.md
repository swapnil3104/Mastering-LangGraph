# Notes — Agent Supervision

> Module: **07 — Building AI Agents** | Lesson: **09**

---

## 1. Introduction

When one agent tries to handle billing refunds, technical outages, compliance policies, and direct customer emails, its system prompt turns into a brittle wall of conflicting rules. **Agent Supervision** introduces a central **oversight layer** — a **Supervisor** — that inspects every request, delegates work to focused specialists, enforces policy thresholds, and **escalates risky actions** instead of executing them blindly.

---

## 2. What Is the Concept?

**Supervision** combines two tightly related production ideas:
1. **Supervisor Routing (Hub-and-Spoke):** A central `supervisor` node decides which specialist worker runs next (`billing_worker`, `tech_worker`, `escalate`, or `FINISH`). Every worker returns control back to `supervisor` so oversight stays centralized.
2. **Policy & Escalation Gates:** Before high-impact actions execute (e.g., refunds over \$500, deleting data, sending external emails), the supervisor routes to an **escalation / human-in-the-loop (HITL)** node rather than letting a worker auto-approve.

---

## 3. Why It Is Important

- **Bounded Permissions (Least Privilege):** Each worker only holds the tools and instructions for its narrow domain.
- **Centralized Auditability:** Every delegation, worker output, and escalation decision passes through one supervisor log.
- **Safe Autonomy:** Low-risk requests resolve automatically; high-risk or ambiguous requests pause cleanly for human review.

---

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **Supervisor** | Central coordinator node that selects the next worker, checks policy, or terminates. |
| **Specialist Worker** | Narrowly scoped node (or sub-agent) responsible for one domain capability. |
| **Escalation Gate** | Branch routing sensitive/uncertain actions to a human review queue or safe hold state. |
| **Delegation Budget** | Cap (`max_delegations`) preventing supervisor ↔ worker ping-pong loops. |
| **HITL (`interrupt` / `HumanInTheLoopMiddleware`)** | LangGraph/LangChain mechanism to pause a checkpointed graph until a human approves, edits, or rejects. |
| **Audit Trail** | Append-only record of `(actor, decision, reason)` across the run. |

---

## 5. How It Works Internally

```text
Request: "Issue a $750 refund for duplicate billing on order 42."

1. supervisor inspects request -> detects billing domain + refund amount $750 (>= $500 threshold)
   -> Command(goto="escalation", update={"audit_log": ["supervisor->escalation: refund $750 >= $500"]})
2. escalation marks status="awaiting_human_approval" and returns safe holding message
   -> END (no money moved automatically!)

Request: "App returns HTTP 500 on login."

1. supervisor -> Command(goto="tech_worker")
2. tech_worker diagnoses & writes draft -> returns to supervisor
3. supervisor sees tech_worker finished -> Command(goto=END, update={"status": "resolved"})
```

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S(["START"]) --> SUP["supervisor<br/>Inspect state, policy & budget"]
    SUP -- "billing" --> BW["billing_worker"]
    SUP -- "tech" --> TW["tech_worker"]
    SUP -- "high risk / policy" --> ESC["escalation<br/>Hold / Human Approval"]
    SUP -- "done or budget hit" --> E(["END"])
    BW --> SUP
    TW --> SUP
    ESC --> E
```

---

## 7. Important APIs, Classes, Methods & Parameters

### Current APIs (`langgraph>=1.0.0`, `langchain>=1.0.0`)

| API | Package | Purpose |
| :--- | :--- | :--- |
| `Command(update=..., goto=...)` | `langgraph.types` | Idiomatic supervisor routing to workers, escalation, or `END`. |
| `StateGraph` | `langgraph.graph` | Wires hub-and-spoke topology (`worker -> supervisor`). |
| `interrupt(payload)` | `langgraph.types` | Pauses a graph (with a checkpointer) for real human approval/input (covered deeply in Module 08/HITL). |
| `HumanInTheLoopMiddleware` | `langchain.agents.middleware` | Prebuilt approval gate inside `langchain.agents.create_agent`. |

> **Deprecation Note:** `langgraph.prebuilt.create_react_agent` is deprecated in LangGraph v1. If a worker node wraps a prebuilt tool-calling agent, use `from langchain.agents import create_agent`.

---

## 8. Syntax & Code Explanations

```python
def supervisor_node(
    state: SupervisorState,
) -> Command[Literal["billing_worker", "tech_worker", "escalation", "__end__"]]:
    if state["escalated"]:
        return Command(goto=END)
    if state["delegations"] >= state["max_delegations"]:
        return Command(
            update={"status": "max_delegations_reached", "audit_log": ["supervisor->END: budget"]},
            goto=END,
        )
    ...
```

Notice how **risk/policy rules** live in **deterministic Python** inside the supervisor — never rely solely on an LLM prompt saying "please escalate refunds over \$500."

---

## 9. Step-by-Step Implementation

1. Define `SupervisorState` with `request`, `amount`, `worker_outputs` (`operator.add`), `audit_log` (`operator.add`), `delegations`, `max_delegations`, `status`, and `final_response`.
2. Build `supervisor_node` checking: (a) already resolved/escalated, (b) budget cap, (c) deterministic high-risk threshold → `"escalation"`, (d) next needed specialist worker, (e) synthesize final answer → `END`.
3. Build narrow worker nodes (`billing_worker`, `tech_worker`) that append their result and edge directly back to `"supervisor"`.
4. Build `escalation_node` that records `status="awaiting_human_approval"` and routes to `END` without mutating external state.
5. Verify low-risk, multi-domain, and high-risk paths offline.

---

## 10. Practical Examples

See [code/01_agent_supervision.py](./code/01_agent_supervision.py). It exercises 3 offline scenarios:
1. **Low-risk billing refund (\$45):** Delegated to `billing_worker`, auto-resolved by `supervisor`.
2. **Multi-domain outage + billing credit (\$20):** Supervisor routes sequentially to `tech_worker` *and* `billing_worker`, then synthesizes both answers.
3. **High-risk refund (\$750):** Supervisor triggers the deterministic policy gate (`>= $500`) and routes straight to `escalation` (`status="awaiting_human_approval"`) — no worker executes!

---

## 11. Expected Output

*(Illustrative output — `langgraph` is not preinstalled in the audit environment; run locally with `langgraph>=1.0.0` to reproduce.)*

```text
=== 1. Low-Risk Billing Request ($45) ===
Status: resolved | Delegations: 1
Audit: ['supervisor->billing_worker', 'billing_worker:done', 'supervisor->END:resolved']
Final: Billing handled: Approved automated refund of $45.

=== 2. Multi-Domain Request (tech + billing $20) ===
Status: resolved | Delegations: 2
Audit: ['supervisor->tech_worker', 'tech_worker:done', 'supervisor->billing_worker', 'billing_worker:done', 'supervisor->END:resolved']
Final: Tech handled: Restarted auth cache and verified HTTP 200. | Billing handled: Approved automated refund of $20.

=== 3. High-Risk Refund ($750) ===
Status: awaiting_human_approval | Delegations: 0
Audit: ['supervisor->escalation:amount_750>=500', 'escalation:queued']
Final: Escalated for human approval: refund amount $750 exceeds automated limit ($500).

All assertions passed.
```

---

## 12. Real-World Applications

- **Customer Support Desks:** Routing tickets across Billing, Shipping, Tech Support, and Fraud Review.
- **Enterprise IT / SecOps:** Auto-remediating low-risk alerts while escalating production firewall or IAM changes to on-call engineers.
- **Financial Operations:** Tiered approval matrices (agent auto-approves <\$100, manager approval \$100–\$1000, director >\$1000).
- **Healthcare / Legal Intake:** Separating informational triage from licensed human review.

---

## 13. Advantages & Limitations

**Advantages**
- Least-privilege separation between domain workers.
- Deterministic policy enforcement and full routing audit log.
- Scales gracefully as new specialist workers are added.

**Limitations**
- Every hop bounces through the supervisor, adding extra latency/LLM calls compared to direct handoffs.
- Supervisor itself can become a bottleneck if given 20+ vague workers without clear boundaries.

---

## 14. Common Mistakes & Troubleshooting

1. **Relying on prompt-only policy limits:** An attacker can prompt-inject around `"don't refund >$500"`. Always enforce thresholds in deterministic code.
2. **Supervisor ping-ponging `worker_a <-> worker_b`:** Always track completed workers and cap `delegations <= max_delegations`.
3. **Forgetting to route workers back to `supervisor`:** Without the return edge (or explicit handoff), the graph stops prematurely after one worker runs.
4. **Exposing full internal context unnecessarily:** Give workers only the slice of state they actually need.

---

## 15. Best Practices

- Enforce **money/security/compliance limits in code**, never solely in prompts.
- Keep an append-only **`audit_log`** recording every delegation and escalation reason.
- Bound **`max_delegations`** and avoid delegating to the same worker twice unless explicitly required.
- Pair escalation nodes with **checkpointing + `interrupt()`** (Module 08) for true async pause/resume HITL workflows.

---

## 16. Comparison with Related Concepts

| Pattern | Control Flow | Best For |
| :--- | :--- | :--- |
| **Single Agent (Lesson 02)** | One loop owns all tools | Small tool sets (<10 tools) |
| **Supervisor (this lesson)** | Central hub delegates to specialists | Clear domains, policy gates, auditability |
| **Swarm / Peer Handoffs** | Workers transfer directly to each other | Low-latency conversational handoffs |
| **Plan-and-Execute (Lesson 06)** | Upfront step list executed sequentially | Ordered multi-step tasks |

---

## 17. Key Takeaways

1. Supervision centralizes **routing, policy enforcement, and audit logging** in one node.
2. High-risk thresholds must be enforced **deterministically in Python**, escalating to a safe holding/approval node.
3. Bound `max_delegations` so supervisor ↔ worker loops always terminate cleanly.
4. Combine hub-and-spoke supervision with `interrupt()` / `HumanInTheLoopMiddleware` for production approvals.

---

## 18. Interview Questions & Answers

**Q1: Why use a Supervisor instead of putting all tools on one ReAct agent?**
**A:** Narrow specialist workers have sharper tool-selection accuracy, enforce least-privilege access, stay easier to prompt and test independently, and let the supervisor enforce centralized policy and escalation rules.

**Q2: How do you protect a \$500 refund limit against prompt injection?**
**A:** Enforce the threshold deterministically in Python inside the supervisor or tool wrapper (never rely only on system prompt instructions). Even if a user tricks an LLM into proposing a \$750 refund, the code routes straight to `escalation`.

**Q3: What causes supervisor ping-pong loops and how do you stop them?**
**A:** Ambiguous worker outputs or overlapping worker descriptions cause the supervisor to re-delegate repeatedly. Prevent it with explicit completion flags per domain, `max_delegations`, and `recursion_limit`.

**Q4: How do LangGraph `interrupt()` and `HumanInTheLoopMiddleware` upgrade a simulated escalation node?**
**A:** With a checkpointer enabled, `interrupt(payload)` durably persists graph state and pauses execution until an external system resumes the same `thread_id` with a human's approval, rejection, or edited parameters.

**Q5: What is the latency trade-off of hub-and-spoke supervision vs. direct peer handoffs?**
**A:** Hub-and-spoke adds an extra supervisor invocation after every worker finishes, increasing latency and tokens — but delivers superior auditability, policy enforcement, and centralized error handling.

---

## 19. Official Documentation & References

- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Graph API (`Command`, `StateGraph`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain Agents (`HumanInTheLoopMiddleware`)](https://docs.langchain.com/oss/python/langchain/agents)
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1)
- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents)
