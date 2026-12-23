# 🕸️ Network of Agents in LangGraph

> **Module:** `10 — Multi-Agent Systems` | **Lesson:** `04 — Network of Agents`  
> **Runtime Target:** `langgraph >= 1.0.0`, `langchain >= 1.0.0`, `python >= 3.11`  
> **Repository Path:** `10-multi-agent-systems/04-network-of-agents/notes.md`

---

## 1. Introduction

Centralized supervisors are great for structured orchestration, but they add an extra hop on every turn and become a bottleneck when specialists naturally know *who should go next*. In customer support, travel booking, or collaborative debugging, a **billing agent** often knows immediately when a user suddenly asks an **infrastructure question** — it does not need a boss to relay the message.

The **Network of Agents** pattern (also known as a **decentralized swarm** or **peer-to-peer mesh**) lets specialist agents route control **directly to one another** using `Command(goto=...)` without passing through a central coordinator.

---

## 2. What Is a Network of Agents?

A **Network of Agents** is a **decentralized multi-agent topology** where:

- Every agent is a **peer node** (or subgraph) in a `StateGraph`.
- Each agent can either **finish** (`END`) or **transfer control directly** to another peer agent (`Command(goto="peer")`).
- There is **no permanent central supervisor** sitting between every interaction.
- Optional **active-agent tracking** (`active_agent`) lets multi-turn conversations resume directly with whichever specialist last handled the user.

---

## 3. Why It Is Important

- **Lower Hop Latency:** Peer-to-peer routing takes **1 transition** (`billing -> tech`) instead of 2 (`billing -> supervisor -> tech`).
- **Natural Multi-Turn Ownership:** Once a user is handed to the `tech_support` specialist, follow-up questions can go straight back to `tech_support` without re-triaging from scratch.
- **No Single Prompt Bottleneck:** Each peer only needs routing rules for its **immediate neighbors**, not the entire organization.
- **Fluid Collaborative Problem Solving:** Ideal for open-ended brainstorming, peer review, negotiation, and dynamic customer-service conversations.

---

## 4. Core Concepts & Terminology

| Term | Meaning | LangGraph Primitive |
| :--- | :--- | :--- |
| **Peer Mesh / Swarm** | Topology where agents hand off directly to allowed neighbor peers | `StateGraph` with `Command(goto=peer)` |
| **Active Agent** | Pointer to whichever specialist currently owns the conversation | `active_agent: str` in persisted state |
| **Allowed Neighbors** | Explicit adjacency whitelist restricting who each agent may call | `Command[Literal["peer_b", "__end__"]]` |
| **Ping-Pong Loop** | Pathological oscillation `A -> B -> A -> B ...` burning tokens and hops | Guarded by `visit_counts`, `hop_count`, `recent_pairs` |
| **Hop Budget** | Hard cap on total peer transfers per turn/request | `hops` / `max_hops` + `recursion_limit` |
| **Sticky Routing** | Resuming a multi-turn thread at `active_agent` on the next user message | Entry router reading `state["active_agent"]` |
| **Blackboard / Shared Context** | Common state fields updated by peers as knowledge accumulates | `Annotated[list[...], operator.add]` |

---

## 5. How It Works Internally

In a LangGraph network:

1. **Entry (`router` or sticky entry):** On the first turn, an entry node (or `triage`) selects an initial peer. On subsequent turns with a checkpointer, it routes straight to `state["active_agent"]`.
2. **Peer execution:** The active peer inspects the request + distilled shared context, performs its domain work, and checks **loop/budget guards** before deciding whether to transfer.
3. **Direct transfer (`Command`):**
   - If finished: returns `Command(update={"final_answer": ..., "active_agent": self_name}, goto=END)`.
   - If transfer needed and guard passes: returns `Command(update={"hop_count": n+1, "handoff_history": [...], "active_agent": target}, goto=target)`.
   - If **ping-pong detected** (e.g., returning to the exact peer that just sent it without new progress, or `hop_count >= max_hops`): escalates cleanly to a `fallback_terminator` node → `END`.

```python
# Ping-pong guard intuition:
# Track recent edges like ("billing", "tech") and ("tech", "billing").
# If the reverse pair already happened or hop_count >= max_hops -> stop safely!
```

---

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    START((START)) --> TR["Triage\n(Sticky Entry)"]
    TR --> B["Billing Peer"]
    TR --> T["Tech Support Peer"]
    TR --> R["Refunds Peer"]

    B <-->|"Command(goto=...)"| T
    B <-->|"Command(goto=...)"| R
    T <-->|"Command(goto=...)"| R

    B -->|"Budget / Ping-Pong Guard"| FB["Fallback / Escalate"]
    T -->|"Budget / Ping-Pong Guard"| FB
    R -->|"Budget / Ping-Pong Guard"| FB

    B --> END((END))
    T --> END
    R --> END
    FB --> END
```

---

## 7. Important APIs, Classes, Methods & Parameters

| API / Import | Purpose in Network Topology |
| :--- | :--- |
| `from langgraph.types import Command` | Enables direct peer-to-peer routing with atomic state update. |
| `Command[Literal["tech", "refunds", "fallback", "__end__"]]` | Restricts and documents **allowed neighbors** per peer node. |
| `from langgraph.graph import StateGraph, START, END` | Defines peers, sticky entry node, and fallback terminator. |
| `Annotated[list[str], operator.add]` | Tracks `handoff_history` and `visited_edges` safely across hops. |
| `from langgraph.checkpoint.memory import InMemorySaver` | Persists `active_agent` across multi-turn conversations (sticky routing). |
| `from langchain.agents import create_agent` | Modern (`>= 1.0.0`) factory for LLM peer agents (replaces `langgraph.prebuilt.create_react_agent`). |
| `config={"recursion_limit": N}` | Runtime backstop catching bugs if a peer forgets a hop guard. |

---

## 8. Syntax & Code Explanations

### 8.1 Shared Guard Helper Against Ping-Pong & Hop Blowup

```python
def guard_transfer(
    state: NetworkState,
    sender: str,
    target: str,
) -> tuple[bool, str]:
    """Return (allowed, reason) before a peer hands off to another peer."""
    if state["hop_count"] >= state["max_hops"]:
        return False, f"max_hops ({state['max_hops']}) reached"
    reverse_edge = f"{target}->{sender}"
    if reverse_edge in state["edges_taken"]:
        return False, f"ping_pong detected ({reverse_edge} already taken)"
    return True, "ok"
```

**Why edge-pair checks beat `hop_count` alone:**
With `max_hops=8`, an `A <-> B` oscillation wastes 8 full LLM turns before stopping. Detecting `B->A` after `A->B` catches the ping-pong loop **immediately** on hop 2 (unless you explicitly allow one round-trip with a typed `progress_made=True` token!).

### 8.2 Peer Node with Restricted Neighbor Type

```python
def billing_peer(
    state: NetworkState,
) -> Command[Literal["tech", "refunds", "fallback", "__end__"]]:
    query = state["request"].lower()
    if "crash" in query or "api error" in query:
        allowed, reason = guard_transfer(state, "billing", "tech")
        if not allowed:
            return Command(
                update={"escalation_reason": reason, "trace": [f"billing:blocked:{reason}"]},
                goto="fallback",
            )
        return Command(
            update={
                "active_agent": "tech",
                "hop_count": state["hop_count"] + 1,
                "edges_taken": ["billing->tech"],
                "notes": ["billing:verified active paid plan"],
                "trace": ["billing->tech"],
            },
            goto="tech",
        )
    return Command(
        update={
            "active_agent": "billing",
            "final_answer": "Billing resolved: invoice updated.",
            "trace": ["billing:done"],
        },
        goto=END,
    )
```

---

## 9. Step-by-Step Implementation

1. **Map the peer adjacency matrix** — explicitly list which agents are allowed to hand off to which (avoid unconstrained all-to-all unless necessary).
2. **Design `NetworkState`** — include `active_agent`, `hop_count`, `max_hops`, `edges_taken`, `notes` (accumulated facts), and `escalation_reason`.
3. **Write a pure `guard_transfer` helper** — check both `max_hops` and ping-pong cycles centrally so every peer reuses identical rules.
4. **Implement each peer node** — leave a concise note for the next peer describing what was already checked (so peers do not repeat work).
5. **Add a `fallback` terminator node** — produce a graceful escalation summary instead of crashing with `GraphRecursionError`.
6. **Test four scenarios** — direct resolution (0 transfers), multi-hop chain (`billing -> tech -> refunds`), forced ping-pong loop detection, and `max_hops` exhaustion.

---

## 10. Practical Examples

See [code/01_network_of_agents.py](./code/01_network_of_agents.py) for a complete runnable offline 3-peer support network (`billing`, `tech`, `refunds`) with a `fallback` node, ping-pong edge detector, `hop_count` guard, sticky entry, and full assertions across 4 scenarios.

---

## 11. Expected Output

Running `python 10-multi-agent-systems/04-network-of-agents/code/01_network_of_agents.py` with `langgraph >= 1.0.0` installed produces output similar to the following *(illustrative — `langgraph` is not preinstalled in this audit environment)*:

```text
=== Network of Agents Demo (Offline) ===
Chain trace: triage->billing -> billing->tech -> tech->refunds -> refunds:done
Accumulated notes: ['billing:active_pro_plan', 'tech:confirmed_api_outage_502', 'refunds:approved_prorated_credit']
Final answer: Approved $45 prorated refund for confirmed API 502 outage on Pro plan.

Ping-pong test trace: triage->billing -> billing->tech -> tech:blocked:ping_pong detected (billing->tech already taken) -> fallback:escalated
Hop-cap test trace: triage->billing -> billing:blocked:max_hops (0) reached -> fallback:escalated

All assertions passed.
```

---

## 12. Real-World Applications

- **Multi-Department Customer Support Swarm:** Billing, Tech Support, Refunds, and Fraud teams transferring live customer threads directly.
- **Travel Concierge Mesh:** Flight Booking, Hotel Search, Visa Advisor, and Itinerary Optimizer handing off seamlessly as user priorities shift.
- **DevOps Incident Response:** Triage, Logs/Metrics Detective, DB Reliability, and Rollback Executor collaborating directly on live alerts.
- **Peer-Review / Debate Systems:** Proposer, Critic, Fact-Checker, and Arbiter exchanging arguments until consensus or round cap.

---

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Lower latency (1 hop per transfer vs. 2 with supervisor) | Harder to reason about global execution paths (emergent behavior) |
| Natural sticky ownership for multi-turn chats | High risk of **ping-pong loops** (`A <-> B`) without explicit guards |
| Decentralized prompts — peers only know direct neighbors | Harder to enforce global compliance/auditing across every peer |
| Flexible when workflows cannot be predetermined cleanly | Debugging non-deterministic paths requires strong tracing |

---

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| **Unrestricted all-to-all mesh** | Peers bounce unpredictably to unrelated specialists | Whitelist allowed neighbors via `Command[Literal[...]]` and concise handoff rules. |
| **No ping-pong detection** | `A -> B -> A -> B` burns `recursion_limit` | Track `edges_taken` / `visit_counts` and cap transfers in a shared guard helper. |
| **Forgetting to leave context on transfer** | Next peer asks the user the same questions again | Append a distilled fact to `notes` before calling `Command(goto=next_peer)`. |
| **Not updating `active_agent`** | Follow-up turn restarts at triage instead of current specialist | Always write `"active_agent": target` on transfer and `"active_agent": self` on answer. |
| **Using a network for a fixed pipeline** | Nondeterministic ordering and wasted tokens | If order is known (`A -> B -> C`), use static edges instead of peer LLM routing. |

---

## 15. Best Practices

1. **Always restrict neighbor topology** — not every agent needs edges to every other agent.
2. **Centralize loop guards** — put `max_hops` and ping-pong checks in a shared, unit-tested Python helper.
3. **Pass distilled progress notes** — tell the receiving peer what you already verified and *why* you transferred.
4. **Provide a `fallback` / human-escalation node** — never let blocked transfers silently fail or crash.
5. **Persist `active_agent`** with a checkpointer (`InMemorySaver` in dev, Postgres in prod) for smooth multi-turn sticky routing.
6. **Cap peer count** — networks become hard to debug past **4–6 peers**; introduce a supervisor or hierarchy above that scale.

---

## 16. Comparison with Related Concepts

| Pattern | Routing Authority | Latency / Hops | Predictability | Ping-Pong Risk |
| :--- | :--- | :---: | :---: | :---: |
| **Network of Agents** | Decentralized peers | Lowest (1 hop) | Lower | High (must guard) |
| **Supervisor Pattern** | Central coordinator | Medium (2 hops) | High | Low–Medium |
| **Hierarchical Teams** | Multi-level coordinators | Medium–High | High | Low |
| **Agent Handoffs (`05`)** | Transfer tool / `Command` mechanic | 1 hop | Medium–High | Guardable via state |

---

## 17. Key Takeaways

- A **Network of Agents** replaces the central hub with direct peer-to-peer `Command(goto=...)` routing.
- It shines for **conversational multi-domain support** and **sticky multi-turn ownership** where hops matter.
- It **must** be paired with **allowed-neighbor whitelists**, **edge-based ping-pong detection**, **`max_hops` budgets**, and a **fallback terminator**.

---

## 18. Interview Questions & Answers

1. **Q: How does a Network of Agents differ from a Supervisor architecture?**  
   **A:** In a Supervisor architecture, all workers report back to one central node that decides every next step (hub-and-spoke, 2 hops per transition, high global control). In a Network, peer agents transfer directly to allowed neighbors via `Command(goto=...)` (mesh, 1 hop per transition, lower latency and natural sticky ownership, but higher loop risk and harder global auditing).

2. **Q: Why is `recursion_limit` alone insufficient to protect a network of agents?**  
   **A:** `recursion_limit` throws a hard `GraphRecursionError` after wasting many tokens and LLM calls. An explicit `guard_transfer()` checking `edges_taken` for ping-pong oscillations and `hop_count >= max_hops` stops loops early and routes gracefully to a `fallback` escalation node with diagnostic context.

3. **Q: What is "sticky routing" in a decentralized multi-agent chat system?**  
   **A:** Saving `active_agent` in checkpointed state so the *next* user message on the same `thread_id` routes directly back to the specialist who handled the previous turn, skipping unnecessary re-triage until that specialist decides a transfer is needed.

4. **Q: How do you handle legitimate round-trips (`A -> B -> A`) while still preventing infinite ping-pong?**  
   **A:** Track both edge-pair counts and whether **new progress state** changed (e.g., `verified_facts_count` incremented, or allowing at most `max_visits_per_agent=2`). Only permit `B -> A` if progress was made and visit caps are not exceeded.

5. **Q: When should you *abandon* a network topology for a Supervisor or static workflow?**  
   **A:** When the number of agents exceeds ~5–6, when strict compliance ordering is mandatory (e.g., *always* verify auth before refunds), or when audit logs must trace every transition through one centralized policy gate.

---

## 19. Official Documentation & References

- [LangChain Multi-Agent Overview (Handoffs)](https://docs.langchain.com/oss/python/langchain/multi-agent)
- [LangGraph Graph API (`Command`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
