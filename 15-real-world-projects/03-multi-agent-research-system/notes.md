# Notes — Multi-Agent Research System

> Module: **15 — Real-World Projects** | Project: **03 — Multi-Agent Research System**

## 1. Introduction

When a single agent prompt tries to plan searches, gather multi-angle facts, detect contradictions, draft executive prose, and critique its own output simultaneously, instructions blur together and quality degrades. A **Multi-Agent Research System** decomposes responsibilities into specialist **subgraphs** coordinated by a **Supervisor**. Each specialist operates over focused state and clear completion criteria while the Supervisor maintains global progress and enforces termination bounds.

## 2. Problem Statement & Scope

**Problem:** Produce a balanced, decision-ready technical briefing (architecture trade-offs, quantitative findings, risks, and recommendation) by coordinating specialized autonomous roles without duplicating work, losing provenance, or entering infinite revision cycles.

**In Scope:**
- Parent Supervisor graph routing via `Command(goto=..., update=...)`.
- Four compiled subgraphs: `researcher`, `analyst`, `writer`, and `critic`.
- Parallel `Send` fan-out inside `researcher_subgraph` across market, technical, and risk angles.
- Structured contradiction/trade-off extraction inside `analyst_subgraph`.
- Rubric scoring (`score`, `feedback`, `passed`) inside `critic_subgraph` triggering bounded rewrites.
- Append-only `handoff_log` ledger recording every agent transition.

**Out of Scope (offline capstone):**
- Separate microservice deployment per agent (discussed under production deployment).
- Real LLM tool calls or asynchronous streaming across distributed queues.

## 3. Why LangGraph Fits

- **Composable Subgraphs:** A compiled `StateGraph` behaves just like a node inside another `StateGraph`, letting teams test, version, and reuse specialists independently.
- **Explicit Handoffs (`Command`):** The Supervisor returns `Command(goto="analyst", update={...})` so routing state and control flow cannot drift apart.
- **Checkpointing Propagation:** Passing `checkpointer=InMemorySaver()` on the parent graph automatically checkpoints parent and child subgraph execution.
- **Fine-Grained Parallelism Inside Specialists:** The Researcher subgraph can internally use `Send` without exposing worker plumbing to the Supervisor or Writer.

## 4. Core Concepts & State Schema Design

- **Parent `OrchestratorState`:**
  - `topic`: user research brief topic.
  - `research_notes`: list of normalized findings produced by `researcher`.
  - `analysis`: structured summary dict (`themes`, `contradictions`, `key_metrics`, `recommendation`).
  - `draft`: current briefing Markdown string.
  - `critique`: structured rubric result (`passed`, `score`, `feedback`).
  - `revision_count` / `max_revisions`: bounds writer–critic loops.
  - `step_count` / `max_steps`: hard global circuit breaker preventing runaway supervisor loops.
  - `final_brief`: final delivered artifact.
  - `handoff_log`: `Annotated[list[str], operator.add]` shared append-only ledger.
- **Private `ResearcherState` (isolated subgraph schema!):**
  - `topic`: passed in by wrapper node.
  - `angles`: `["technical", "adoption", "risks"]`.
  - `raw_notes`: `Annotated[list[dict[str, str]], operator.add]` for internal `Send` fan-out.
  - `research_notes`: output list mapped back to parent state.

**Design Pattern:** Using a **wrapper node** around `researcher_subgraph` translates between `OrchestratorState` and private `ResearcherState`, preventing internal fields (`angles`, `raw_notes`) from polluting the parent state schema.

## 5. How It Works Internally

1. **`supervisor`** inspects parent state in deterministic priority order:
   - Guardrail: if `step_count >= max_steps` → `Command(goto="finalize")`.
   - If `not research_notes` → dispatch `"researcher"`.
   - Else if `not analysis` → dispatch `"analyst"`.
   - Else if `not draft` → dispatch `"writer"`.
   - Else if `not critique` or (`not critique["passed"]` and `revision_count <= max_revisions` and needs rewrite) → dispatch `"critic"` (if draft is newer than critique) or `"writer"` (if critique failed).
   - Else → `"finalize"`.
2. **`researcher` (wrapper → `researcher_subgraph`)** runs `plan_angles` → `Send` fan-out to 3 `gather_angle` workers → `curate_notes`, returning `research_notes` back to `supervisor`.
3. **`analyst` (compiled subgraph)** runs `cluster_themes` → `detect_contradictions` → `synthesize_analysis`, producing structured `analysis`.
4. **`writer` (compiled subgraph)** runs `outline_brief` → `draft_prose`. On revision 0 it omits the `## Recommendation` section to simulate a rubric failure; on revision ≥ 1 it incorporates `critique["feedback"]`.
5. **`critic` (compiled subgraph)** runs `score_rubric`, checking for Executive Summary, Trade-offs/Contradictions, and Recommendation sections. Returns `{passed, score, feedback}` and increments `revision_count` on failure.
6. **`finalize`** formats the approved brief with quality badge, handoff summary, and note count.

**Crucial invariant:** Track `draft_version` and `critiqued_version` integers so `supervisor` always knows whether the latest draft has already been reviewed by `critic` (preventing an accidental double-critique or skipped critique).

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    START([START]) --> SUP["supervisor<br/>(Command router + step budget)"]
    SUP -->|"1. no notes"| RES["researcher_subgraph<br/>(plan -> Send x3 -> curate)"]
    SUP -->|"2. no analysis"| ANA["analyst_subgraph<br/>(themes -> contradictions)"]
    SUP -->|"3. no draft / failed critique"| WRI["writer_subgraph<br/>(outline -> draft)"]
    SUP -->|"4. unreviewed draft"| CRI["critic_subgraph<br/>(rubric score + feedback)"]
    SUP -->|"5. passed or budget hit"| FIN["finalize<br/>(Assemble final brief)"]
    RES --> SUP
    ANA --> SUP
    WRI --> SUP
    CRI --> SUP
    FIN --> END([END])
```

## 7. Important APIs, Classes, Methods, and Parameters

| API | Module | Role in This Project |
| :--- | :--- | :--- |
| `StateGraph` (parent & child) | `langgraph.graph` | Compiles modular specialist subgraphs and the Supervisor |
| `Command(goto=..., update=...)` | `langgraph.types` | Drives Supervisor dispatch and explicit state updates |
| `Send(node, payload)` | `langgraph.types` | Runs parallel angle research inside `researcher_subgraph` |
| `operator.add` | stdlib `operator` | Merges `raw_notes` and cross-agent `handoff_log` safely |
| `InMemorySaver` | `langgraph.checkpoint.memory` | Shared checkpointer propagating through parent & subgraphs |

## 8. Syntax & Code Explanations

**Version-Tracking Invariant in the Supervisor:**
```python
if state["draft_version"] > state["critiqued_version"]:
    return Command(goto="critic", update={"step_count": next_step, "handoff_log": [...]})
if not state["critique"].get("passed", False) and state["revision_count"] <= state["max_revisions"]:
    return Command(goto="writer", update={"step_count": next_step, "handoff_log": [...]})
return Command(goto="finalize", update={"step_count": next_step, "handoff_log": [...]})
```
Without `draft_version` vs. `critiqued_version`, a supervisor routing purely on `if not critique["passed"]` would loop straight back to `writer` or `critic` incorrectly after a fresh rewrite.

## 9. Step-by-Step Implementation

1. Define `OrchestratorState` and isolated `ResearcherState`.
2. Build and compile `researcher_subgraph` (with internal `Send` fan-out), `analyst_subgraph`, `writer_subgraph`, and `critic_subgraph`.
3. Wrap `researcher_subgraph` in a thin node function to translate schemas cleanly.
4. Add `analyst`, `writer`, and `critic` compiled subgraphs directly as parent nodes (they share the subset of keys they read/write).
5. Implement `supervisor` with strict `step_count` and `draft_version`/`critiqued_version` checks.
6. Connect each specialist node unconditionally back to `supervisor`, add `finalize -> END`, compile with `InMemorySaver()`, and verify via assertions.

## 10. Practical Architecture Code (`langgraph>=1.0.0`)

See [code/01_multi_agent_research_system.py](./code/01_multi_agent_research_system.py). It demonstrates:
- Four real compiled LangGraph subgraphs (not just plain functions).
- Schema isolation via wrapper node (`researcher`) vs. shared-key direct mounting (`analyst`, `writer`, `critic`).
- Complete handoff audit ledger, intentional revision cycle recovery, and step-budget protection.

## 11. Expected Output

> **Note:** `langgraph` is not preinstalled in this audit environment; output below is **illustrative** of running `code/01_multi_agent_research_system.py` with `langgraph>=1.0.0`.

```text
=== Multi-Agent Research Brief ===
# Executive Brief: Evaluating LangGraph vs. Custom Orchestrators
## Executive Summary
...
## Key Findings & Trade-offs
...
## Contradictions & Risks
...
## Recommendation
...
=== Handoff Log ===
  supervisor -> researcher (step=1)
  researcher[technical]: gathered 1 note(s)
  researcher[adoption]: gathered 1 note(s)
  researcher[risks]: gathered 1 note(s)
  supervisor -> analyst (step=2)
  analyst: synthesized 3 themes and 1 contradiction
  supervisor -> writer (step=3)
  writer: produced draft v1
  supervisor -> critic (step=4)
  critic: scored draft v1 = 0.67 (passed=False)
  supervisor -> writer (step=5)
  writer: produced draft v2
  supervisor -> critic (step=6)
  critic: scored draft v2 = 1.00 (passed=True)
  supervisor -> finalize (step=7)
All assertions passed.
```

## 12. Real-World Production Deployment Considerations

- **Context Window Isolation:** Subgraphs prevent raw search dumps from entering `writer` or `critic` prompts; only curated `research_notes` and `analysis` cross boundaries.
- **Cost & Token Budgets:** Track cumulative tokens per subgraph and abort gracefully to `finalize` (with a partial-draft warning) if spend exceeds a job ceiling.
- **Deterministic vs. LLM Supervisor:** For well-structured pipelines (research → analyze → write → critique), a deterministic Python supervisor is cheaper, faster, and far more reliable than an LLM router; reserve LLM supervisors for truly open-ended ad-hoc delegation.
- **Async Parallelism & Distributed Workers:** In high-throughput systems, run `researcher_subgraph` workers asynchronously with rate limits or deploy heavy subgraphs as separate LangGraph Server / HTTP services behind the Supervisor.
- **Evaluation:** Score each subgraph independently (Researcher recall, Analyst contradiction F1, Critic calibration against human editors) before evaluating end-to-end briefs.

## 13. Advantages & Limitations

**Advantages:**
- High modularity: each specialist subgraph can be unit-tested and swapped independently.
- Clear audit trail (`handoff_log`) makes debugging multi-agent failures straightforward.
- Deterministic version tracking eliminates supervisor-critic race/ping-pong bugs.

**Limitations:**
- Higher latency and token cost than a single-pass research pipeline due to multi-stage handoffs.
- Shared state schemas across directly mounted subgraphs require discipline to avoid accidental key collisions.
- Star-topology supervisors become a central bottleneck if many peer agents chat back and forth rapidly.

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Calling `critic` without comparing `draft_version > critiqued_version` | Infinite writer→critic→writer loop | Track integer versions for drafts and critiques |
| Returning `raw_notes` reducer key to parent without declaring it | Silent drop or schema mismatch | Translate inside a wrapper node around isolated subgraphs |
| Unbounded `supervisor` routing | `GraphRecursionError` | Always enforce `max_steps` AND `max_revisions` |
| Over-using LLM routing for fixed stage dependencies | Flaky loops, wasted tokens | Use deterministic rules whenever state predicates decide the next stage |
| Passing full message histories into every specialist | Context bloat and degraded focus | Pass structured state artifacts (`research_notes`, `analysis`, `critique`) |

## 15. Best Practices

- Keep specialist outputs structured (dicts/TypedDicts) rather than passing unparsed prose blobs between agents.
- Give each subgraph its own unit tests and fake LLM fixtures.
- Log every supervisor transition with `step_count` and trigger reason.
- Compile subgraphs *without* their own `InMemorySaver()` when they inherit checkpointing from the parent graph (unless they specifically need independent thread state).

## 16. Comparison with Alternative Designs

| Dimension | Single Monolithic Agent | Peer Swarm (Handoff Mesh) | Supervisor + Subgraphs |
| :--- | :--- | :--- | :--- |
| Control & debuggability | Easy but brittle prompts | Harder to trace emergent loops | High (centralized ledger + rules) |
| Context isolation | Poor (one huge prompt) | Moderate | Excellent (private subgraph states) |
| Testability | End-to-end only | Complex multi-peer mocking | Strong (unit-test each subgraph) |
| Flexibility | Low | Very high | High (bounded & predictable) |

## 17. Key Takeaways

- Treat multi-agent orchestration as **modular systems engineering**: isolate state, define crisp artifact contracts, and log every handoff.
- Combine Supervisor routing (`Command`) with intra-subgraph parallelism (`Send`) to get both clarity and speed.
- Always pair `max_revisions` with a global `max_steps` circuit breaker and explicit draft/critique version counters.

## 18. Interview Questions & Answers

**Q1. When should you mount a subgraph directly vs. wrapping it inside a Python node function?**
Mount directly when the subgraph operates on a clean subset of the parent state keys with compatible names and reducers. Wrap it inside a node function when the subgraph uses a private/incompatible state schema (like `ResearcherState.angles` and `raw_notes`) so you can explicitly transform inputs and outputs and avoid polluting the parent state.

**Q2. How do you stop a Supervisor + Critic system from entering an infinite rewrite loop?**
Use three safeguards together: (1) integer version tracking (`draft_version` vs. `critiqued_version`) so the supervisor knows what has been reviewed, (2) a per-loop cap (`max_revisions`) for the writer–critic cycle, and (3) a hard global `max_steps` circuit breaker inside the supervisor that forces routing to `finalize`.

**Q3. Why prefer passing structured artifacts (`research_notes`, `analysis`) between agents instead of sharing one giant `messages` list?**
A shared raw transcript grows linearly with every tool call and inter-agent chatter, wasting tokens, causing context distraction, and making deterministic routing fragile. Structured state artifacts give each specialist precisely the fields it needs and let you validate handoffs programmatically.

**Q4. Should the Supervisor itself always be an LLM?**
No. Use a deterministic Python Supervisor when transitions depend on clear state invariants (missing notes → researcher, unreviewed draft → critic). Reserve an LLM-driven Supervisor for ambiguous, open-ended user requests where the next specialist cannot be inferred from state presence/quality metrics alone.

**Q5. How do checkpoints behave when a parent graph contains compiled subgraphs?**
When only the parent graph is compiled with a checkpointer (e.g., `InMemorySaver` or `PostgresSaver`), LangGraph automatically propagates checkpointing to child subgraphs inside a namespace keyed by the parent thread, preserving full inspectability and `interrupt()` support inside subgraphs.

**Q6. What happens if `researcher_subgraph` fails on one angle in production?**
With per-worker error handling or `RetryPolicy` on `gather_angle`, a single failing channel retries and—if permanently down—records a warning note rather than crashing the whole briefing. The Analyst can then explicitly surface a *"limited data on risks angle"* caveat.

## 19. Official Documentation & References

- [Multi-Agent Systems (Supervisor & Subgraphs)](https://docs.langchain.com/oss/python/langchain/multi-agent)
- [Use the Graph API (`Command`, `Send`, Subgraphs)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [Persistence & Checkpointers](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)
