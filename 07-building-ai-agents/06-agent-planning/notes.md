# Notes — Agent Planning

> Module: **07 — Building AI Agents** | Lesson: **06**

---

## 1. Introduction

When a user asks an agent to *"prepare a launch-readiness report checking billing, latency, open incidents, and mitigation steps"*, a single-step ReAct agent must hold the entire goal in working memory while juggling raw tool outputs. **Agent Planning** solves this by explicitly decomposing the goal into a **visible, mutable plan** before execution starts — and updating that plan as facts arrive.

---

## 2. What Is the Concept?

In the **Plan-and-Execute** pattern:
1. **Planner:** Takes the user objective and emits an ordered (or DAG-structured) list of concrete steps.
2. **Executor:** Pops the next pending step and executes it (deterministically or via a bounded tool-calling sub-agent).
3. **Re-Planner:** Inspects the remaining plan *plus* all completed step results and either:
   - Continues with the remaining steps,
   - **Revises** the plan (inserts/removes steps based on discoveries), or
   - **Finalizes** and returns the synthesized answer.

---

## 3. Why It Is Important

- **Global Coherence:** Long tasks stay aligned with the original goal instead of drifting after 4–5 tool outputs.
- **Tiered Model Routing:** You can run a strong reasoning model *once* for planning/re-planning and a fast, inexpensive model (or plain Python) for executing each routine step.
- **Inspectability & Approval:** Users can review, edit, or approve the plan *before* expensive or mutating actions run.
- **Adaptability:** Unlike a rigid static script, a re-planner handles surprises (e.g., finding a degraded service and inserting a diagnostic step).

---

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **Plan** | Explicit list of pending sub-goals stored in state (`plan: list[str]` or typed `PlanStep` objects). |
| **Past Steps / Results** | Accumulated `(step, result)` log stored via an `operator.add` reducer. |
| **Re-Planner** | Node that evaluates progress after each step and decides: finish, keep going, or rewrite remaining steps. |
| **Static Planning** | Generate the plan once and execute blindly (cheaper, brittle on surprises). |
| **Dynamic Re-Planning** | Revise the plan after observations (more resilient, higher token cost). |
| **Re-Plan Limit** | Hard cap preventing infinite "plan → tweak → re-plan" churn. |

---

## 5. How It Works Internally

```text
Objective: "Audit search service launch readiness"

1. Planner creates:      ["check_metrics:search", "check_incidents:search", "draft_report"]
2. Executor runs step 1: "search latency=420ms (degraded)"
3. Re-Planner sees degraded latency -> INSERTS "check_recent_deploy:search" before "draft_report"!
4. Executor runs step 2: "0 open critical incidents"
5. Executor runs step 3: "deploy v2.4.1 rolled out 30m ago"
6. Executor runs step 4: "draft_report"
7. Re-Planner sees plan is empty -> synthesizes final response -> END.
```

In LangGraph, each node reads/updates structured fields (`objective`, `plan`, `past_steps`, `replan_count`, `response`) rather than burying the plan in unstructured chat history.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S(["START"]) --> P["planner<br/>Generate initial step list"]
    P --> EX["executor<br/>Pop & run plan[0]"]
    EX --> RP["replanner<br/>Inspect past_steps & plan"]
    RP --> D{"Plan finished<br/>or max replans?"}
    D -- "Continue / Revise" --> EX
    D -- "Done" --> F(["END<br/>Final synthesized response"])
```

---

## 7. Important APIs, Classes, Methods & Parameters

### Current APIs (`langgraph>=1.0.0`, `langchain>=1.0.0`)

| API | Package | Purpose |
| :--- | :--- | :--- |
| `StateGraph(PlanExecuteState)` | `langgraph.graph` | Orchestrates planner → executor → replanner cycle. |
| `Annotated[list[tuple[str, str]], operator.add]` | `typing` / `operator` | Append-only log of executed `(step, output)` tuples. |
| `Command(update=..., goto=...)` | `langgraph.types` | Cleanly lets `replanner` either update `plan` and jump to `"executor"`, or set `response` and jump to `END`. |
| `with_structured_output(PlanSchema)` | `BaseChatModel` | Forces real LLMs to emit validated Pydantic plan lists instead of prose bullets. |
| `Send(node, payload)` | `langgraph.types` | Optional fan-out for executing independent plan steps in parallel. |

> **Deprecation Note:** `langgraph.prebuilt.create_react_agent` is deprecated in LangGraph v1. If your `executor` node delegates a step to a prebuilt tool-calling agent, use `from langchain.agents import create_agent`.

---

## 8. Syntax & Code Explanations

```python
class PlanExecuteState(TypedDict):
    objective: str
    plan: list[str]                                         # Remaining steps (replaced on update)
    past_steps: Annotated[list[tuple[str, str]], operator.add]  # Append-only log
    replan_count: int
    max_replans: int
    response: str
```

Notice the **two different update semantics**:
- `plan` has **no reducer** → returning `{"plan": new_steps}` **replaces** the remaining plan cleanly when the re-planner inserts or removes steps.
- `past_steps` **has `operator.add`** → returning `{"past_steps": [(step, result)]}` **appends** history without losing prior observations.

---

## 9. Step-by-Step Implementation

1. Define `PlanExecuteState` separating `plan` (mutable queue) from `past_steps` (append-only log).
2. Implement `planner_node` returning the initial ordered step list.
3. Implement `executor_node` popping `plan[0]`, executing it, and returning `{"plan": plan[1:], "past_steps": [(step, output)]}`.
4. Implement `replanner_node` using `Command[Literal["executor", "__end__"]]` to insert adaptive follow-up steps if needed, enforce `max_replans`, or finalize `response`.
5. Wire `START -> planner -> executor -> replanner` and verify both normal and adaptive re-plan paths offline.

---

## 10. Practical Examples

See [code/01_agent_planning.py](./code/01_agent_planning.py). It implements an offline **Plan-and-Execute + Dynamic Re-Planner** graph that audits a service:
- For `"payments"` (healthy), it runs the original 3-step plan straight through (`replan_count == 0`).
- For `"search"` (degraded), the re-planner detects `"degraded"` in the metrics result, **dynamically inserts** `"check_recent_deploy:search"`, executes it, and includes the deploy finding in the final report.

---

## 11. Expected Output

*(Illustrative output — `langgraph` is not preinstalled in the audit environment; run locally with `langgraph>=1.0.0` and `langchain-core>=1.0.0` to reproduce.)*

```text
=== 1. Healthy Service (no replan needed) ===
Steps executed: 3 | Replans: 0
Final: Audit for 'payments': metrics=healthy (18ms) | incidents=0 open | summary=ready

=== 2. Degraded Service (dynamic replan inserts deploy check) ===
Steps executed: 4 | Replans: 1
Ran steps: ['check_metrics:search', 'check_recent_deploy:search', 'check_incidents:search', 'draft_report:search']
Final: Audit for 'search': metrics=degraded (420ms) | deploy=v2.4.1 (30m ago) | incidents=0 open | summary=hold

All assertions passed.
```

---

## 12. Real-World Applications

- **Research & Market Intelligence:** Plan queries → execute parallel searches → re-plan to resolve contradictions → write cited memo.
- **Incident Response / SRE:** Gather baseline signals → dynamically drill down into whichever service looks unhealthy → compile RCA draft.
- **Multi-Step Code Migrations:** Break a repo upgrade into file batches → run tests → re-plan to fix newly exposed breakages.
- **Enterprise Workflow Automation:** Present an editable execution plan to a human reviewer before running mutations.

---

## 13. Advantages & Limitations

**Advantages**
- Keeps long-horizon tasks structured and auditable.
- Supports cheap-executor + smart-planner cost optimization.
- Easy to insert human-in-the-loop approval right after `planner`.

**Limitations**
- Higher initial latency (extra planning call before the first tool runs).
- Overkill for simple 1–2 tool lookups (plain ReAct is faster).
- Re-planner can churn endlessly unless bounded by `max_replans` and explicit deduplication.

---

## 14. Common Mistakes & Troubleshooting

1. **Letting the re-planner re-add completed steps:** Always pass `past_steps` explicitly and deduplicate against already-completed step IDs in code.
2. **Storing `plan` with an `operator.add` reducer:** Causes old steps to linger instead of being popped/replaced!
3. **Unbounded re-planning:** Always cap `replan_count <= max_replans` and preserve `recursion_limit`.
4. **Over-broad step descriptions:** Steps like `"handle everything"` force the executor back into vague reasoning. Write concrete, testable step specs.
5. **Forgetting to handle empty `plan` in `executor`:** Always check `if not state["plan"]` before indexing `plan[0]`.

---

## 15. Best Practices

- Keep `plan` **declarative and replaceable** (no reducer) and `past_steps` **append-only** (`operator.add`).
- Add a **deterministic deduplication check** whenever the re-planner modifies `plan`.
- Use **structured outputs** (Pydantic models) for planner/replanner calls.
- Combine Plan-and-Execute with **checkpointing** (Module 08) so long plans survive crashes and resume cleanly from step `k`.

---

## 16. Comparison with Related Concepts

| Pattern | Upfront Plan? | Mid-Flight Adaptation? | Best Horizon |
| :--- | :---: | :---: | :--- |
| **ReAct (Lesson 02)** | No | Yes (per step) | 1–5 steps |
| **Static Plan-and-Execute** | Yes | No | Fixed multi-step SOP |
| **Dynamic Plan-and-Execute (this lesson)** | Yes | Yes (re-planner) | 5–15+ steps with surprises |
| **Orchestrator-Worker (Lesson 10)** | Yes (task split) | Usually 1 fan-out wave | Parallelizable subtasks |

---

## 17. Key Takeaways

1. Separating **planning** from **execution** prevents long-horizon drift and cuts model costs.
2. Dynamic **re-planning** handles real-world surprises without abandoning global structure.
3. Use replace semantics for `plan` and append semantics (`operator.add`) for `past_steps`.
4. Always cap `replan_count` and deduplicate newly proposed steps against `past_steps`.

---

## 18. Interview Questions & Answers

**Q1: Why can Plan-and-Execute be both cheaper AND more accurate than ReAct on complex tasks?**
**A:** Planning happens once (or a few times) with a strong reasoning model, while routine steps run on a cheaper/faster executor model with focused context — reducing repeated reasoning over giant histories and keeping the overall goal visible.

**Q2: Why should `plan` NOT use the `operator.add` reducer while `past_steps` SHOULD?**
**A:** `plan` is a mutable remaining-work queue that shrinks as steps complete and gets replaced during re-planning. `past_steps` is an append-only execution log preserving every prior observation.

**Q3: How do you prevent a re-planner from looping infinitely by inserting the same follow-up step repeatedly?**
**A:** Combine three guards: (1) track completed step keys in `past_steps` and filter duplicates deterministically in code, (2) enforce `max_replans`, and (3) keep a graph-level `recursion_limit`.

**Q4: When is plain ReAct better than Plan-and-Execute?**
**A:** On short, fast, 1–3 hop queries where the overhead of an upfront planner call adds latency and tokens without improving accuracy.

**Q5: How would you execute independent plan steps concurrently in LangGraph?**
**A:** Represent steps with explicit `depends_on` IDs, compute the ready frontier (steps whose dependencies are all complete), and fan them out in parallel using LangGraph's `Send` API, merging results back into `past_steps` via `operator.add`.

---

## 19. Official Documentation & References

- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Graph API (`StateGraph`, `Command`, `Send`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain Agents (`create_agent`)](https://docs.langchain.com/oss/python/langchain/agents)
- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents)
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1)
