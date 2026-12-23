# Notes — Agent Design Patterns

> Module: **07 — Building AI Agents** | Lesson: **10 (Capstone)**

---

## 1. Introduction

Great agent engineers do not invent a brand-new architecture for every project. Instead, they draw from a **small, battle-tested catalog of composable patterns** — starting with the simplest deterministic workflow and layering dynamic routing, parallel fan-out (`Send`), evaluation loops, or autonomous tool loops *only* where the problem demands it.

---

## 2. What Is the Concept?

The 6 canonical agentic design patterns (synthesizing Anthropic's *Building Effective Agents* and LangGraph's official guide):

1. **Prompt Chaining:** Fixed sequential stages (`A -> B -> C`) with optional validation gates between steps.
2. **Routing:** Classify input once and branch to a specialized handler (`router -> {A | B | C}`).
3. **Parallelization:** Run independent tasks concurrently — either **Sectioning** (different subtasks) or **Voting** (same task run multiple times for consensus).
4. **Orchestrator-Workers:** A central orchestrator dynamically decomposes an input into `N` subtasks, fans them out with **`Send`**, and synthesizes the collected results.
5. **Evaluator-Optimizer (Reflection):** Generator ↔ Critic loop refining output against explicit criteria (Lesson 08).
6. **Autonomous Agent (ReAct / Custom):** Open-ended LLM ↔ Tool loop bounded by stop conditions (Lessons 02–05).

---

## 3. Why It Is Important

- **Shared Vocabulary:** Architects immediately understand trade-offs when you say *"a router feeding an orchestrator-worker pipeline with a final deterministic evaluator."*
- **Composable Simplicity:** Every pattern maps directly to small, reusable `StateGraph` nodes and edges.
- **Cost & Latency Control:** You isolate expensive/dynamic steps (e.g., orchestrator fan-out or reflection) away from fast deterministic steps (routing, validation, aggregation).

---

## 4. Core Concepts & Terminology

| Pattern | Control Flow | LangGraph Primitive |
| :--- | :--- | :--- |
| **Prompt Chaining** | Linear DAG | `add_edge("a", "b")` |
| **Routing** | Single branch | `add_conditional_edges` or `Command` |
| **Parallelization (Sectioning/Voting)** | Fixed fan-out → fan-in | Multiple edges from node + reducer (`operator.add`) |
| **Orchestrator-Workers** | *Dynamic* fan-out (`N` known at runtime) → fan-in | `Send(node, arg)` + reducer (`operator.add`) |
| **Evaluator-Optimizer** | Bounded critique cycle | `Command` / conditional edge + `max_revisions` |
| **Autonomous Agent** | Cyclic LLM ↔ Tool loop | `create_agent` or `StateGraph` + `ToolNode` + `tools_condition` |

---

## 5. How It Works Internally

The secret to **Orchestrator-Workers** in LangGraph is **`Send`**:
- A conditional edge function returns `[Send("worker", {"section": s}) for s in state["sections"]]`.
- LangGraph spawns `N` parallel instances of `"worker"` in the **next superstep** — even when `N` is only known at runtime (e.g., 2 sections for a quick brief, 5 sections for an executive report).
- Each worker returns `{"completed_sections": [draft]}`. Because `completed_sections` uses `Annotated[list[str], operator.add]`, LangGraph safely **fans in** all worker outputs into a single list before invoking `synthesizer`.

---

## 6. Architecture & Execution Flow

The capstone pipeline in [code/01_agent_design_patterns.py](./code/01_agent_design_patterns.py) composes **Routing + Orchestrator-Worker (`Send`) + Evaluator**:

```mermaid
flowchart TD
    S(["START"]) --> R{"router<br/>simple vs complex?"}
    R -- "simple" --> FAST["fast_answer<br/>Single-step response"]
    R -- "complex" --> ORCH["orchestrator<br/>Plan dynamic sections"]
    ORCH --> W1["worker (Send #1)"]
    ORCH --> W2["worker (Send #2)"]
    ORCH --> WN["worker (Send #N)"]
    W1 --> SYN["synthesizer<br/>Fan-in & combine"]
    W2 --> SYN
    WN --> SYN
    SYN --> EV["evaluator<br/>Quality gate"]
    FAST --> E(["END"])
    EV --> E
```

---

## 7. Important APIs, Classes, Methods & Parameters

### Current APIs (`langgraph>=1.0.0`, `langchain>=1.0.0`)

| API | Package | Purpose |
| :--- | :--- | :--- |
| `Send(node: str, arg: Any)` | `langgraph.types` | Dynamic map-reduce fan-out to `N` parallel worker invocations. |
| `Command(update=..., goto=...)` | `langgraph.types` | Atomic state update + dynamic routing (router, evaluator, supervisor). |
| `Annotated[list[T], operator.add]` | `typing` / `operator` | Safe parallel fan-in reducer for worker outputs. |
| `StateGraph` | `langgraph.graph` | Composes all 6 patterns seamlessly in one graph (or nested subgraphs). |
| `create_agent(..., middleware=[...])` | `langchain.agents` | High-level single-agent builder (replaces deprecated `langgraph.prebuilt.create_react_agent`). |
| `ToolNode`, `tools_condition` | `langgraph.prebuilt` | Stable tool loop primitives usable inside any worker node. |

---

## 8. Syntax & Code Explanations

```python
from langgraph.types import Send

def dispatch_workers(state: ReportState) -> list[Send]:
    # Dynamic fan-out: N is determined at runtime by orchestrator_node.
    return [
        Send("section_worker", {"section": section})
        for section in state["sections"]
    ]

builder.add_conditional_edges("orchestrator", dispatch_workers, ["section_worker"])
builder.add_edge("section_worker", "synthesizer")
```

Important detail:
- The third argument `["section_worker"]` tells LangGraph's graph validator/renderer the possible targets of `dispatch_workers`.
- Each `section_worker` invocation receives its **own** narrow payload (`{"section": section}`), NOT the whole parent state — keeping workers isolated and fast!

---

## 9. Step-by-Step Implementation

1. Define parent `ReportState` with `completed_sections: Annotated[list[str], operator.add]` and a small `WorkerInput(TypedDict)` for `Send`.
2. Add a **`router`** node using `Command` to send simple questions to `fast_answer` and multi-part topics to `orchestrator`.
3. Add **`orchestrator`** to determine the dynamic list of `sections` to research/write.
4. Fan out with **`Send`** to parallel `section_worker` nodes; fan back into **`synthesizer`**.
5. Pass the synthesized report through an **`evaluator`** quality gate before `END`.
6. Verify **both** fast-path and orchestrated fan-out paths offline.

---

## 10. Practical Examples

See [code/01_agent_design_patterns.py](./code/01_agent_design_patterns.py). It runs two scenarios offline:
1. **Simple query (`"What is LangGraph?"`):** Routed straight to `fast_answer` → `END` (0 workers, minimal latency).
2. **Complex report (`"Generate launch report for payments"`):** Routed to `orchestrator` → fans out 3 parallel `section_worker` tasks via **`Send`** (`executive_summary`, `risks`, `next_steps`) → `synthesizer` combines them → `evaluator` verifies all 3 sections are present and sets `passed=True`.

---

## 11. Expected Output

*(Illustrative output — `langgraph` is not preinstalled in the audit environment; run locally with `langgraph>=1.0.0` to reproduce.)*

```text
=== 1. Simple Query (Router -> fast_answer) ===
Route: fast | Workers run: 0 | Passed: True
Output: Quick answer: LangGraph builds stateful, cyclic AI workflows and agents.

=== 2. Complex Report (Router -> Orchestrator -> 3x Send -> Synthesizer -> Evaluator) ===
Route: complex | Workers run: 3 | Passed: True
Report:
- [executive_summary] Summary of payments launch readiness.
- [risks] Top risk: peak-load latency monitoring for payments.
- [next_steps] Next step: run canary rollout for payments.

All assertions passed.
```

---

## 12. Real-World Applications

- **Document / Proposal Generators:** Route short emails straight to a fast model; fan out RFPs into parallel section writers with compliance review.
- **Due-Diligence & Research Platforms:** Orchestrator generates `N` research angles → parallel web/doc workers → synthesis → citation evaluator.
- **Code Review Systems:** Fan out specialized checks in parallel (security, performance, style, tests) → aggregate comments → severity filter.
- **Customer Support Triage:** Fast path for FAQs; deep multi-worker path for complex account disputes.

---

## 13. Advantages & Limitations

**Advantages**
- Matches compute spend to task difficulty (fast path vs. deep orchestrated path).
- True dynamic parallelism via `Send` slashes wall-clock latency for multi-part outputs.
- Modular nodes can be developed, mocked, and unit-tested independently.

**Limitations**
- Over-composing patterns too early hurts debuggability and increases baseline latency.
- Parallel fan-out can spike API rate limits if `N` is unbounded (always cap `len(sections)`!).
- State schemas need careful design when mixing parent state and `WorkerInput` payloads.

---

## 14. Common Mistakes & Troubleshooting

1. **Missing reducer on fan-in field:** If `completed_sections` lacks `operator.add`, parallel workers raise an `InvalidUpdateError` (multiple concurrent writes to the same non-reduced key!).
2. **Unbounded `Send` fan-out:** An orchestrator emitting 100 sections can hit rate limits immediately. Cap `sections = sections[:MAX_WORKERS]`.
3. **Forgetting to pass possible targets to `add_conditional_edges(..., ["section_worker"])`:** Breaks Mermaid visualization of `Send` targets.
4. **Building a complex orchestrator when a 3-node chain works:** Always climb the complexity ladder *only* when simpler patterns measurably fail.

---

## 15. Best Practices

- **Complexity Ladder:** Single prompt → Prompt chain → Router → Parallelization → Orchestrator-Worker → Reflection → Autonomous Agent. Stop at the first rung that meets quality targets.
- **Always bound fan-out (`MAX_WORKERS`) and cycles (`max_revisions`, `recursion_limit`).**
- **Isolate worker state** with a minimal `TypedDict` passed via `Send`.
- **Measure cost, latency, and pass rate** across fast vs. complex routes separately.
- **Verify end-to-end offline** with deterministic fakes before wiring real LLMs.

---

## 16. Comparison with Related Concepts

| Pattern | Fan-out Known at Compile Time? | Cycles? | Primary Win |
| :--- | :---: | :---: | :--- |
| **Prompt Chaining** | N/A | No | Simplicity & intermediate gates |
| **Routing** | N/A | No | Cost/latency matching per intent |
| **Static Parallelization** | Yes | No | Concurrent fixed subtasks / voting |
| **Orchestrator-Worker (`Send`)** | No (runtime) | No | Dynamic divide-and-conquer |
| **Evaluator-Optimizer** | N/A | Yes | Iterative quality convergence |
| **ReAct / Autonomous Agent** | N/A | Yes | Open-ended tool-driven exploration |

---

## 17. Key Takeaways

1. Combine patterns intentionally: **fast routes** for simple tasks, **dynamic `Send` fan-out** for multi-part work, and **deterministic evaluators** for quality gates.
2. Parallel fan-in keys **must** use a reducer such as `Annotated[list[str], operator.add]`.
3. Always cap dynamic fan-out (`MAX_WORKERS`), revisions, delegations, and `recursion_limit`.
4. Choose the **simplest** pattern that solves the problem reliably — modularity beats cleverness every time.

---

## 18. Interview Questions & Answers

**Q1: What is the difference between static parallelization and Orchestrator-Workers (`Send`) in LangGraph?**
**A:** Static parallelization defines a fixed set of branches at graph-build time (e.g., always run tone, safety, and accuracy checks in parallel). Orchestrator-Workers uses `Send` to decide at *runtime* how many worker instances to spawn and what payload each receives — like a map-reduce step.

**Q2: What happens if 3 parallel `Send` workers write to a state field that does NOT have a reducer?**
**A:** LangGraph raises an `InvalidUpdateError` because multiple concurrent nodes tried to overwrite the same channel in one superstep. Adding a reducer like `Annotated[list[str], operator.add]` merges all 3 outputs deterministically.

**Q3: Why put a `router` in front of an `orchestrator-worker` pipeline?**
**A:** To prevent paying multi-worker orchestration cost and latency on trivial questions. Simple intents take a fast single-node path while complex requests trigger full decomposition and verification.

**Q4: What is Anthropic's core engineering recommendation in *Building Effective Agents*?**
**A:** Start with the simplest solution possible (direct prompts or deterministic workflows), keep abstractions transparent, invest heavily in tool interface quality (ACI), and add agentic autonomy only when it demonstrably improves outcomes.

**Q5: How do you protect an Orchestrator-Worker graph from exploding API bills?**
**A:** Cap the maximum number of subtasks emitted by the orchestrator (`sections[:MAX_WORKERS]`), run workers on smaller/faster models where appropriate, enforce per-worker timeouts/retries, and set a hard `recursion_limit`.

---

## 19. Official Documentation & References

- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents)
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Graph API (`Send`, `Command`, `StateGraph`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain Agents (`create_agent`)](https://docs.langchain.com/oss/python/langchain/agents)
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1)
- [ReAct Paper (Yao et al., 2022)](https://arxiv.org/abs/2210.03629)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
