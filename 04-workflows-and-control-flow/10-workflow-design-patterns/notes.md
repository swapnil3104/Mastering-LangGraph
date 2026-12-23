# Notes — Workflow Design Patterns

> Module: **04 — Workflows & Control Flow** | Subtopic: **10 — Workflow Design Patterns**

---

## 1. Introduction

Knowing individual graph APIs (`add_edge`, `add_conditional_edges`, `Command`, `Send`, subgraphs) is like knowing bricklaying tools. Designing reliable production systems requires knowing the **architectural blueprints** those tools build.

In LangGraph's official **Workflows and Agents** guide, Anthropic/LangChain distill real-world LLM systems into **five composable workflow patterns**: **Prompt Chaining**, **Routing**, **Parallelization**, **Orchestrator-Worker**, and **Evaluator-Optimizer**. Understanding when to pick each—and when *not* to jump straight to an open-ended autonomous agent—separates brittle demos from dependable engineering.

---

## 2. What Is the Concept?

### Workflows vs Agents
- **Workflows:** Code paths and control flow are **explicitly orchestrated** by you in the graph topology. Highly predictable, auditable, cost-bounded, and testable.
- **Agents:** An LLM **dynamically decides** which tools to invoke and how many steps to take at runtime inside a loop. Flexible for open-ended problems, but less predictable and higher variance.

The five **workflow design patterns** span the sweet spot of reliability + capability:

1. **Prompt Chaining:** Sequential steps, optionally with a programmatic gate checking intermediate output before continuing.
2. **Routing:** Classify input once and dispatch to one specialized handler (or fallback).
3. **Parallelization:** Execute independent subtasks concurrently (*sectioning*) or multiple checks on the same input (*voting*) and aggregate.
4. **Orchestrator-Worker:** A planner/orchestrator dynamically decomposes an input into *N* subtasks, fans them out via `Send`, and synthesizes the results.
5. **Evaluator-Optimizer:** One node generates/refines an output while a second node evaluates it against criteria, looping back up to `max_attempts`.

---

## 3. Why It Is Important

- **Right-sized complexity:** Always choose the *simplest* pattern that meets accuracy and latency requirements.
- **Shared team vocabulary:** Saying "we'll use an Orchestrator-Worker feeding an Evaluator-Optimizer" communicates topology, latency, cost, and failure modes in one sentence.
- **Reusable blueprints:** Once built offline with deterministic stubs (like this module!), plugging in real LLMs in Module 05 preserves all routing, reducer, and safety guarantees.
- **Better observability & evals:** Every pattern has distinct, measurable KPIs (gate pass rate, routing accuracy, straggler latency, worker failure rate, average loop attempts).

---

## 4. Core Concepts & Terminology

| Pattern | LangGraph Primitives | Latency Profile | Cost Profile |
| :--- | :--- | :--- | :--- |
| **Prompt Chaining** | `add_edge`, `add_sequence`, optional gate | Sum of steps ($t_1 + t_2 + \dots$) | Fixed, predictable |
| **Routing** | `add_conditional_edges` + `path_map` | Classifier + 1 specialist | Minimal (skips other branches) |
| **Parallelization** | Static fan-out + reducers + fan-in | $\max(t_1, t_2, \dots, t_k)$ | Moderate (all branches run) |
| **Orchestrator-Worker** | Planner + `Send` + reducer + synthesizer | Plan + $\max_N(t_w)$ + Synth | Scales with runtime task count $N$ |
| **Evaluator-Optimizer** | Bounded cycle + feedback + `max_attempts` | Multiplied by attempts ($1..M$) | Bounded worst-case ($M\times$ pass) |

---

## 5. How It Works Internally

Each pattern maps cleanly to Pregel superstep execution:

- **Prompt Chaining:** Strict sequence of single-node supersteps; optional gate node checks invariants (e.g., JSON valid, contains required headings) and either continues or exits/re-routes.
- **Routing:** Superstep 1 writes classification metadata; conditional branch selects exactly one specialist for Superstep 2.
- **Parallelization:** Superstep 2 runs *k* fixed nodes simultaneously against the same snapshot and reconciles updates via reducers (`operator.add`, custom dict reducers).
- **Orchestrator-Worker:** Superstep 1 plans a runtime list of subtasks; `Send` spawns *N* isolated worker instances in Superstep 2; Superstep 3 reduces sorted worker outputs.
- **Evaluator-Optimizer:** Alternates `generate -> evaluate` across supersteps until `passed` is `True` or `attempts >= max_attempts`, guarded by `recursion_limit`.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    subgraph P1["1. Prompt Chaining"]
        direction LR
        C1["Draft"] --> G1{"Gate"} -->|"pass"| C2["Polish"]
    end

    subgraph P2["2. Routing"]
        direction LR
        R0["Classify"] -->|"A"| RA["Spec A"]
        R0 -->|"B"| RB["Spec B"]
    end

    subgraph P3["3. Parallelization"]
        direction LR
        PA["Input"] --> PW1["Check 1"] & PW2["Check 2"] --> PM["Aggregate"]
    end

    subgraph P4["4. Orchestrator-Worker"]
        direction LR
        OP["Plan"] -->|"Send"| OW1["Worker 1"] & OWN["Worker N"] --> OS["Synthesize"]
    end

    subgraph P5["5. Evaluator-Optimizer"]
        direction LR
        EG["Generate"] --> EE["Evaluate"] -->|"fail & < max"| EG
        EE -->|"pass / max"| ED["Done"]
    end
```

---

## 7. Important APIs, Classes, Methods & Parameters

All five patterns use the exact LangGraph v1.0 surface covered across Module 04:

- `StateGraph(State, input_schema=..., output_schema=...)`
- `START`, `END`
- `builder.add_edge(...)`, `builder.add_sequence(...)`
- `builder.add_conditional_edges(src, router, path_map)`
- `builder.add_node("merge", fn, defer=True)`
- `Annotated[list[T], operator.add]` & custom pure reducers
- `from langgraph.types import Command, Send`
- `config={"recursion_limit": ..., "max_concurrency": ...}`

---

## 8. Syntax & Code Explanations

### Choosing Pattern Signatures Quickly
- Need fixed order with a sanity check? → **Prompt Chaining** (`add_edge` + gate conditional edge).
- Need to pick 1 specialist out of *K*? → **Routing** (classifier node + `add_conditional_edges` + `"fallback"`).
- Need *K* known checks at once? → **Parallelization** (static fan-out + `add_edge([...], "join")` + reducers).
- Don't know how many subtasks *N* until runtime? → **Orchestrator-Worker** (`Send` + narrow `WorkerState` + `operator.add`).
- Need iterative refinement against clear rubric criteria? → **Evaluator-Optimizer** (cycle + `attempts < max_attempts` + feedback log).

### Hybrid Composition in Production
Real systems frequently compose 2–3 patterns together as **subgraphs**:
```
START -> Route (is simple FAQ or deep report?)
           |-- simple -> Prompt Chain -> END
           |-- deep   -> Orchestrator-Worker (Send) -> Evaluator-Optimizer (loop) -> END
```
Because every pattern is just a compiled `StateGraph`, composing them cleanly is effortless!

---

## 9. Step-by-Step Implementation

1. **Start with the simplest pattern:** Test whether a single LLM call or **Prompt Chain** already satisfies your accuracy target.
2. **Add deterministic gates early:** Validate schemas, length, policy, and citations before spending tokens on downstream steps.
3. **Introduce Routing** when distinct input categories pull one prompt in conflicting directions.
4. **Add Parallelization** when independent latency bottlenecks dominate execution time (or when voting improves reliability).
5. **Adopt Orchestrator-Worker (`Send`)** when tasks decompose dynamically into variable-length subtasks.
6. **Layer on Evaluator-Optimizer** *only* where you have clear, verifiable evaluation criteria (tests, schemas, rubrics, groundedness checks)—never vague subjective loops without a stopping rule.

---

## 10. Practical Examples (`langgraph>=1.0.0`)

See the full runnable offline showcase in [code/01_workflow_design_patterns.py](./code/01_workflow_design_patterns.py). It implements, executes, and asserts **all five canonical workflow patterns** cleanly in one self-contained Python module with zero API keys:
1. `build_prompt_chaining_graph()` — outline → draft → gate (pass or early reject) → polish.
2. `build_routing_graph()` — deterministic intent classifier → billing / technical / fallback handler.
3. `build_parallelization_graph()` — 3 concurrent rubric checks (sectioning) → reducer merge → summary.
4. `build_orchestrator_worker_graph()` — dynamic topic planner → `Send` per section → sorted synthesis.
5. `build_evaluator_optimizer_graph()` — bounded draft → critique → refine loop exiting when passing or at `max_attempts`.

---

## 11. Expected Output

> **Note:** Output below is **illustrative** (`langgraph` is not preinstalled in the audit environment; run `python code/01_workflow_design_patterns.py` with `langgraph>=1.0.0` to observe live output).

```text
=== Five Canonical Workflow Design Patterns ===
  1. Prompt Chaining     -> passed=True  | output='POLISHED: # LangGraph Guide — Concise intro and examples.'
  2. Routing             -> route=technical | queue=ENG-SUPPORT
  3. Parallelization     -> score=3/3    | checks=['clarity', 'length', 'policy']
  4. Orchestrator-Worker -> sections=3   | topics=['architecture', 'deployment', 'testing']
  5. Evaluator-Optimizer -> status=PASSED attempts=3/4

All 5 workflow pattern assertions passed.
```

---

## 12. Real-World Applications

| Domain | Recommended Pattern(s) |
| :--- | :--- |
| Marketing copy translation & QA | **Prompt Chaining** (draft → tone gate → translate → format) |
| Enterprise customer support desk | **Routing** (billing, technical, sales, fallback) |
| Content moderation & guardrails | **Parallelization** (PII + toxicity + policy + tone simultaneously) |
| Deep research / competitive brief | **Orchestrator-Worker** (plan sections → `Send` researchers → synthesize) |
| SQL / code generation with unit tests | **Evaluator-Optimizer** (generate → execute tests → repair loop) |
| Automated RFP / proposal builder | **Hybrid** (Route by deal size → Orchestrator-Worker → Evaluator-Optimizer) |

---

## 13. Advantages & Limitations

### Advantages
- **Predictability & debuggability:** Structured control flow gives clear checkpoints, latency bounds, and failure isolation.
- **Composability:** Every pattern packages neatly as a subgraph inside larger systems.
- **Offline testability:** Control flow, gating, routing, merging, and loop termination can all be verified deterministically before paying for LLM calls.

### Limitations
- **Fixed topology assumptions:** Very open-ended, unpredictable tasks (where even the subtasks depend on live discoveries step-by-step) eventually call for a full autonomous agent loop.
- **Over-engineering trap:** Building an Orchestrator-Worker + Evaluator-Optimizer when a 2-step Prompt Chain suffices wastes latency, tokens, and maintenance effort.

---

## 14. Common Mistakes & Troubleshooting

1. **Jumping straight to an autonomous agent** when a deterministic **Prompt Chain** or **Routing** workflow solves 95% of cases with lower cost and higher reliability.
2. **Using Evaluator-Optimizer without measurable criteria:** If the evaluator can't clearly tell good from bad, the loop either passes garbage or wastes all `max_attempts`.
3. **Forgetting reducers in Parallelization / Orchestrator-Worker:** Leads to `InvalidUpdateError` on concurrent writes.
4. **Ignoring cost multipliers:** A 3-section Orchestrator-Worker where each section runs a 3-attempt Evaluator-Optimizer loop can make `3 * 3 = 9+` model calls! Always budget worst-case steps.
5. **Unbounded fallback/retry loops:** Every cycle must enforce both `max_attempts` and `recursion_limit`.

---

## 15. Best Practices

- **Climb the complexity ladder slowly:** Single call → Prompt Chaining → Routing → Parallelization → Orchestrator-Worker → Evaluator-Optimizer → Autonomous Agent.
- **Put deterministic checks first** (regex, JSON schema, length, unit tests) before spending tokens on LLM-as-a-judge evaluators.
- **Track pattern-specific metrics** (gate pass rate, routing accuracy, worker error rate, average loop iterations, p95 latency).
- **Package sub-patterns as subgraphs** so teams can test and version each blueprint independently.
- **Always validate offline with stubbed deterministic nodes** before plugging in live models.

---

## 16. Comparison with Related Concepts

| Pattern | Dynamic Subtask Count? | Iterative Loop? | Best Mental Model |
| :--- | :---: | :---: | :--- |
| **Prompt Chaining** | No | No | Assembly line with quality gates |
| **Routing** | No (picks 1) | No | Triage desk sending mail to right dept |
| **Parallelization** | No (fixed *k*) | No | Inspection panel running checks at once |
| **Orchestrator-Worker** | **Yes (*N*)** | Optional | Project manager delegating variable tasks |
| **Evaluator-Optimizer** | No | **Yes** | Writer + editor revising until approved |

---

## 17. Key Takeaways

- Start with deterministic workflows before reaching for autonomous agents.
- Master the five blueprints: **Prompt Chaining**, **Routing**, **Parallelization**, **Orchestrator-Worker**, and **Evaluator-Optimizer**.
- Every pattern maps cleanly onto LangGraph v1.0 primitives (`StateGraph`, `add_conditional_edges`, reducers, `defer=True`, `Send`, `Command`, cycles).
- Combine patterns cleanly via **subgraphs** when a single workflow isn't enough.
- Measure latency, cost multipliers, and worst-case step counts on every hybrid architecture.

---

## 18. Interview Questions & Answers

**Q1. Name the five canonical agentic workflow patterns and give one real-world use case for each.**  
1. *Prompt Chaining:* Draft → validate → translate → polish pipeline.  
2. *Routing:* Support ticket classifier dispatching to billing/tech/sales/fallback.  
3. *Parallelization:* Running PII, toxicity, and policy checks concurrently (*sectioning*) or multiple rubric judges (*voting*).  
4. *Orchestrator-Worker:* Deep research planner splitting a prompt into *N* sub-questions via `Send` and synthesizing results.  
5. *Evaluator-Optimizer:* Code/SQL generator running tests and iteratively repairing failures up to `max_attempts`.

**Q2. How do *Parallelization* and *Orchestrator-Worker* differ technically in LangGraph?**  
Parallelization uses **static fan-out** (`add_edge`) with a fixed set of distinct branch nodes known at compile time. Orchestrator-Worker uses **`Send`** to dynamically spawn a variable number of identical worker nodes at runtime based on a planner's output.

**Q3. When does *Evaluator-Optimizer* actually improve results vs waste tokens?**  
It improves results when you have **clear, verifiable evaluation criteria** (unit tests, compiler checks, SQL execution, groundedness rubrics) and actionable critique feedback that helps the generator improve. Without concrete criteria, loops drift, oscillate, or burn budget unnecessarily.

**Q4. Why should you start with workflows instead of jumping directly to a fully autonomous agent?**  
Workflows offer predictable execution paths, deterministic guardrails, lower latency variance, simpler offline testing, and tighter cost bounds. Autonomous agents should be reserved for open-ended tasks where the required sequence of steps genuinely cannot be known in advance.

**Q5. How do you estimate worst-case cost/latency when composing Orchestrator-Worker with Evaluator-Optimizer?**  
Multiply the maximum expected worker count $N_{\max}$ by the maximum loop attempts $M_{\max}$ (plus planning and synthesis calls). Use `max_concurrency`, `max_attempts`, and `recursion_limit` to bound both latency and spend strictly.

**Q6. What single LangGraph concept lets you compose multiple workflow patterns without turning the graph into spaghetti?**  
**Subgraphs** (Topic 07): build and unit-test each pattern as its own compiled `StateGraph`, then mount them cleanly inside a parent orchestrator graph.

---

## 19. Official Documentation & References

- [Workflows and Agents Guide](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Graph API — Use Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Graph API — Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Using Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
