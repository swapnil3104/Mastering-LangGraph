# 🧩 Multi-Agent Design Patterns in LangGraph

> **Module:** `10 — Multi-Agent Systems` | **Lesson:** `10 — Multi-Agent Design Patterns`  
> **Runtime Target:** `langgraph >= 1.0.0`, `langchain >= 1.0.0`, `python >= 3.11`  
> **Repository Path:** `10-multi-agent-systems/10-multi-agent-design-patterns/notes.md`

---

## 1. Introduction

Production multi-agent architectures rarely rely on a single textbook pattern. Instead, experienced LangGraph engineers **compose small, battle-tested design patterns** — a **Router** into a **Parallel Fan-Out**, feeding an **Evaluator-Optimizer** loop, gated by **Human-in-the-Loop approval** — keeping every step as deterministic as possible.

This capstone lesson catalogs the **core multi-agent design patterns**, gives you a pragmatic **decision matrix** for choosing among them, and demonstrates a **hybrid capstone architecture** combining them cleanly.

---

## 2. What Are Multi-Agent Design Patterns?

**Multi-Agent Design Patterns** are reusable structural blueprints solving recurring coordination problems in LLM applications:

1. **Router-Worker:** Fast classification sends each request to the single cheapest capable specialist.
2. **Supervisor (Hub-and-Spoke):** Central orchestrator coordinates 2–6 workers sequentially or adaptively.
3. **Hierarchical Teams:** Multi-level compiled subgraphs scaling cleanly to 10–30+ specialists.
4. **Peer Network / Handoffs:** Decentralized agents transferring control directly with sticky ownership.
5. **Parallel Map-Reduce (`Send`):** Dynamic fan-out over independent items merged deterministically.
6. **Evaluator-Optimizer (Reflection / Critique):** Bounded generate → evaluate → refine loop enforcing quality rubrics.
7. **Multi-Agent Debate & Arbiter:** Contrasting advocates argue pros/cons in parallel; a neutral judge synthesizes the recommendation.
8. **Blackboard Pattern:** Specialists opportunistically read/write typed facts on a shared workspace until convergence.
9. **HITL-Gated Executor:** High-risk actions pause safely at an approval gate (`interrupt()` / review state) before side effects execute.

---

## 3. Why It Is Important

- **Shared Engineering Vocabulary:** Saying *"Router + Parallel Critics + Evaluator-Optimizer"* communicates an entire architecture in seconds.
- **Avoids Over-Engineering:** Knowing the catalog stops you from building a slow autonomous swarm when a simple **Router** or **Prompt Chain** wins.
- **Predictable Failure Modes:** Every pattern has well-understood guardrails (e.g., `max_rounds` for Debate/Evaluator-Optimizer, `edges_taken` for Networks, `merge_by_id` for Map-Reduce).
- **Composable Lego Blocks:** Every pattern maps directly to `StateGraph`, `Command`, `Send`, reducers, and subgraphs.

---

## 4. Core Concepts & Terminology

| Pattern | Core Problem Solved | Primary Guardrail |
| :--- | :--- | :--- |
| **Router-Worker** | Avoid running expensive specialists on simple requests | Fallback default route |
| **Evaluator-Optimizer** | Output must pass a strict rubric (tests, citations, policy) | `max_iterations` + rubric threshold |
| **Debate & Arbiter** | Mitigate single-model confirmation bias on trade-off decisions | Fixed `max_rounds` + structured judge criteria |
| **Blackboard** | Multiple specialists contribute partial clues incrementally | Convergence check + `max_steps` |
| **HITL Gate** | Prevent unreviewed irreversible actions (refunds, deletes, sends) | Durable checkpointer + `interrupt()` |
| **Hybrid Composition** | Real apps need routing + parallelism + critique + approval together | Clear schema boundaries between stages |

---

## 5. How It Works Internally

In a **hybrid production pipeline**, each pattern owns **one stage** and hands a clean typed contract to the next:

1. **Stage 1 — Router:** Deterministic/cheap classifier chooses fast path vs. deep path.
2. **Stage 2 — Parallel Advocates / Critics (`Send`):** Spawns *pro* and *con* (or *security* and *cost*) specialists concurrently in one superstep.
3. **Stage 3 — Arbiter / Synthesizer:** Reads all parallel perspectives via pure reducer and drafts a balanced decision.
4. **Stage 4 — Evaluator-Optimizer (Bounded):** Scores the draft against an explicit rubric (`>= 0.85` to pass). On failure, loops back with actionable critique up to `max_revisions`.
5. **Stage 5 — Risk / HITL Gate:** High-impact recommendations pause or flag `requires_human_approval=True` before final release.

---

## 6. Architecture & Execution Flow

### Capstone Hybrid: Router → Debate (`Send`) → Arbiter → Evaluator-Optimizer → HITL Gate

```mermaid
flowchart TB
    START((START)) --> R["1. Router\n(Fast vs. Deep Path)"]
    R -->|"Simple"| FAST["Fast Answer"] --> END((END))
    R -->|"Complex decision"| PRO["2a. Pro Advocate"]
    R -->|"Complex decision"| CON["2b. Risk / Con Advocate"]
    PRO --> ARB["3. Arbiter / Synthesizer"]
    CON --> ARB
    ARB --> EVAL{"4. Rubric Evaluator\n(Score >= Threshold?)"}
    EVAL -->|"No & rev < max"| ARB
    EVAL -->|"Yes or max reached"| GATE{"5. Risk / HITL Gate"}
    GATE -->|"High risk"| HITL["Pending Human Approval"] --> END
    GATE -->|"Low risk"| OUT["Approved Final Output"] --> END
```

---

## 7. Important APIs, Classes, Methods & Parameters

| API / Import | Role in Design Patterns |
| :--- | :--- |
| `from langgraph.graph import StateGraph, START, END` | Composes heterogeneous patterns inside one unified graph or nested subgraphs. |
| `from langgraph.types import Command, Send` | `Send` for Debate/Map-Reduce fan-out; `Command` for Router, Evaluator-Optimizer, and Gate jumps. |
| `from langgraph.types import interrupt` | Real-world HITL pause inside the Risk Gate (resume via `Command(resume=...)` with checkpointer). |
| `Annotated[list[T], operator.add]` / custom reducer | Merges parallel Debate/Blackboard contributions deterministically. |
| `from langchain.agents import create_agent` | Modern (`>= 1.0.0`) factory for specialists inside any pattern (replaces `langgraph.prebuilt.create_react_agent`). |
| `from langgraph.checkpoint.memory import InMemorySaver` | Enables durable resume for Evaluator-Optimizer debugging and HITL approval gates. |

---

## 8. Syntax & Code Explanations

### 8.1 Pattern Selection Heuristic (Keep It Simple!)

```python
# Always walk UP the complexity ladder only when simpler patterns fail evals:
#   1. Single LLM call / deterministic chain
#   2. Router -> single specialist (fast + cheap)
#   3. Parallel fan-out (`Send`) -> synthesizer
#   4. Evaluator-Optimizer (bounded loop)
#   5. Supervisor (2-6 workers)
#   6. Hierarchical subgraphs (6-30+ workers)
#   7. Peer Network / Handoffs (fluid multi-turn chat ownership)
#   8. Plan-Execute-Replan DAG (complex dynamic dependencies)
```

### 8.2 Debate → Arbiter → Bounded Evaluator Loop

```python
def evaluate_node(state: DesignState) -> Command[Literal["arbiter", "risk_gate"]]:
    draft = state["draft"]
    score = 0.0
    missing: list[str] = []
    if "Pros:" in draft:
        score += 0.35
    else:
        missing.append("Pros:")
    if "Risks:" in draft:
        score += 0.35
    else:
        missing.append("Risks:")
    if "Recommendation:" in draft:
        score += 0.30
    else:
        missing.append("Recommendation:")

    if score >= 0.85 or state["revision"] >= state["max_revisions"]:
        return Command(
            update={"score": score, "feedback": "" if not missing else f"Cap hit; missing {missing}"},
            goto="risk_gate",
        )
    return Command(
        update={"score": score, "feedback": f"Include missing sections: {missing}"},
        goto="arbiter",
    )
```

---

## 9. Step-by-Step Implementation

1. **Start with the simplest viable baseline** — measure quality, latency, and cost before adding agents.
2. **Pick the smallest pattern that solves your actual bottleneck** (latency → `Send`, quality → Evaluator-Optimizer, bias → Debate, tool sprawl → Supervisor/Hierarchy).
3. **Define typed boundary contracts** between every composed pattern stage.
4. **Embed hard safety limits in every loop/fan-out** (`max_revisions`, `max_rounds`, `max_concurrency`, `recursion_limit`).
5. **Gate irreversible actions** behind an explicit risk check + HITL `interrupt()` (paired with a durable checkpointer).
6. **Test every branch offline** (fast path, debate + revision pass, rubric-cap stop, and high-risk HITL flag).

---

## 10. Practical Examples

See [code/01_multi_agent_design_patterns.py](./code/01_multi_agent_design_patterns.py) for a complete runnable offline **capstone hybrid architecture** combining:
1. **Router** (simple request → fast path; strategic decision → deep debate path).
2. **Parallel Debate (`Send`)** (`pro_advocate` & `risk_advocate` running in the same superstep).
3. **Arbiter** synthesizing both arguments into a structured recommendation.
4. **Evaluator-Optimizer** loop checking rubric completeness (`Pros:`, `Risks:`, `Recommendation:`) with bounded `max_revisions`.
5. **Risk / HITL Gate** flagging irreversible production changes for human approval before execution.

---

## 11. Expected Output

Running `python 10-multi-agent-systems/10-multi-agent-design-patterns/code/01_multi_agent_design_patterns.py` with `langgraph >= 1.0.0` installed produces output similar to the following *(illustrative — `langgraph` is not preinstalled in this audit environment)*:

```text
=== Multi-Agent Design Patterns Capstone Demo (Offline) ===
Fast path trace: router->fast_answer -> fast_answer:done
Deep path trace: router->debate_fanout -> arbiter:v1 -> evaluator:revise(0.70) -> arbiter:v2 -> evaluator:pass(1.00) -> risk_gate:hitl_required
Debate arguments merged: 2 (sorted deterministically)
HITL approval required? True (production migration keyword detected)

Synthesized Decision (score=1.00, rev=2):
Pros: Managed Postgres cuts ops toil by 40% and improves PITR reliability.
Risks: Migration downtime risk and vendor lock-in require rollback plan.
Recommendation: Proceed via phased blue-green cutover after human sign-off.

All assertions passed.
```

---

## 12. Real-World Applications

- **Architecture Decision Review Bot:** Debate (Pro vs. Risk) + Arbiter + Rubric Evaluator + Staff Engineer HITL Gate.
- **Enterprise Customer Service Suite:** Router → Sticky Handoff Network → Refunds HITL Approval Gate.
- **Automated Incident Postmortem Generator:** Parallel `Send()` log analyzers → Blackboard timeline → Evaluator-Optimizer memo polish.
- **Regulatory Filing Assistant:** Hierarchical domain teams → Parallel compliance checks → Evaluator citation verifier → Legal sign-off gate.

---

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Matches the exact pattern to each stage's risk/cost profile | Composing too many patterns at once creates complex graphs |
| Reusable building blocks accelerate new system design | Debate/Evaluator loops multiply token bills if uncapped |
| Built-in quality gates and human-safety checkpoints | Requires strong tracing and per-stage evaluation metrics |

---

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| **Pattern tourism (adding Debate + Hierarchy to a simple FAQ)** | 10× cost and 8s latency for trivial answers | Start with Router + single agent; add complexity only when evals demand it. |
| **Evaluator with vague subjective rubric** | Oscillating endless revisions with no convergence | Define concrete, verifiable rubric items and cap `max_revisions=2..3`. |
| **Debate advocates sharing each other's raw draft too early** | Groupthink — second advocate echoes the first | Run round-1 advocates **in parallel** so arguments stay independent. |
| **Forgetting checkpointer before HITL `interrupt()`** | Cannot resume paused execution later | Compile with a checkpointer whenever using `interrupt()`. |
| **No observability across composed stages** | Hard to tell which stage caused latency or bad answers | Record structured stage events (`trace`) and trace with LangSmith. |

---

## 15. Best Practices

1. **Always include a fast path** in production routers so simple requests stay sub-second and cheap.
2. **Make parallel debate truly independent** on round 1 (separate `Send()` branches).
3. **Use deterministic evaluators before LLM-as-judge** (check regex/schema/tests first, then semantics).
4. **Always bound loops** (`max_revisions`, `max_rounds`, `max_steps`, `recursion_limit`).
5. **Pair high-risk actions with explicit HITL gates** and durable checkpointing.
6. **Evaluate end-to-end AND per stage** so regressions pinpoint cleanly to the offending pattern.

---

## 16. Comprehensive Pattern Selection Matrix

| If Your Primary Bottleneck Is… | Choose This Pattern | Lesson |
| :--- | :--- | :---: |
| Easy vs. hard queries wasting money | **Router-Worker** | `08` / `10` |
| 2–6 specialists needing central auditability | **Supervisor Pattern** | `02` |
| 10–30+ specialists or multiple team owners | **Hierarchical Subgraphs** | `03` |
| Multi-turn chat needing low-latency direct transfers | **Network / Handoffs** | `04` / `05` |
| Context rot or leaking sensitive internal notes | **Envelopes + Schema Isolation** | `06` |
| High latency across independent items | **Parallel `Send()` Map-Reduce** | `07` |
| Quality defects catchable by tests/rubrics | **Evaluator-Optimizer** | `10` |
| Complex dependencies + mid-flight failures | **Plan-Execute-Replan DAG** | `09` |
| Confirmation bias on high-stakes decisions | **Parallel Debate & Arbiter** | `10` |
| Irreversible real-world side effects | **HITL-Gated Executor** | `09` (mod) / `10` |

---

## 17. Key Takeaways

- Real production systems **compose patterns pragmatically** — never force everything into one giant supervisor or one giant swarm.
- Climb the **complexity ladder gradually**, backed by evals, cost tracking, and explicit guardrails.
- **Router → Parallel Debate (`Send`) → Arbiter → Evaluator-Optimizer → Risk/HITL Gate** is a versatile blueprint for high-stakes decision workflows.

---

## 18. Interview Questions & Answers

1. **Q: Why does running Pro and Risk Debate advocates in parallel beat running them sequentially?**  
   **A:** Running them in parallel ensures **independence** (preventing anchoring/groupthink where the second advocate merely reacts to or softens the first), while cutting wall-clock latency in half.

2. **Q: How do you prevent an Evaluator-Optimizer loop from oscillating forever?**  
   **A:** Define explicit, concrete rubric criteria (preferably deterministic checks first), pass actionable critique pointing to specific missing items, stop early once the score crosses a threshold, and enforce a hard `max_revisions` cap (typically 2–3) that exits gracefully with the best draft so far.

3. **Q: How would you architect an AI system that handles both trivial FAQ lookups and complex regulated payout decisions?**  
   **A:** Use a **Router** at the entry node: trivial FAQs take a cheap, fast single-node path; regulated payout decisions enter a deeper pipeline (specialist gathering → rubric/policy evaluator → **HITL `interrupt()` approval gate** before executing the payout).

4. **Q: In what order should you add deterministic vs. LLM-based checks inside an Evaluator?**  
   **A:** Run **deterministic checks first** (JSON schema validity, required sections, unit tests, SQL syntax, regex policy rules) because they are free, instant, and 100% reproducible. Only invoke an LLM-as-judge evaluator once structural checks pass.

5. **Q: What are the top 3 production anti-patterns in multi-agent systems?**  
   **A:** (1) **Over-engineering / pattern tourism** (using autonomous swarms when a chain or router works better), (2) **Context rot & missing isolation** (forwarding full raw tool histories across all agents), and (3) **Unbounded loops / missing guards** (no `max_steps`, ping-pong checks, `max_concurrency`, or HITL gates on destructive tools).

6. **Q: When is a Blackboard pattern better than a Supervisor?**  
   **A:** When specialists contribute asynchronous/opportunistic pieces of evidence in no fixed order (e.g., medical differential diagnosis or multi-signal fraud scoring) and a lightweight convergence check monitors whether enough evidence has accumulated on the shared typed state to decide.

---

## 19. Official Documentation & References

- [LangChain Multi-Agent Overview](https://docs.langchain.com/oss/python/langchain/multi-agent)
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Graph API (`Command`, `Send`, Reducers)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
