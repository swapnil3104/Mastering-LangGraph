# Notes — Agent Reflection

> Module: **07 — Building AI Agents** | Lesson: **08**

---

## 1. Introduction

First-pass generation is optimized for *fluency*, not *perfection*. Asking an LLM to write code, a compliance summary, or a technical spec in one shot often omits a required section, violates a length limit, or includes an unsupported claim. **Agent Reflection** splits work into two distinct roles — **Generator** and **Critic / Evaluator** — connected in a bounded refinement loop.

---

## 2. What Is the Concept?

**Reflection** (known in Anthropic's taxonomy as the **Evaluator-Optimizer** pattern) iterates:
1. **Generator** produces an initial draft (or revises the previous draft using specific feedback).
2. **Critic / Evaluator** scores the draft against **explicit criteria** (deterministic checks, unit tests, linters, schema validators, or a separate LLM rubric prompt) and produces actionable feedback.
3. **Router** exits at `END` when the draft **passes** (or when `revision >= max_revisions` / scores plateau); otherwise it loops back to **Generator** with the critique attached.

---

## 3. Why It Is Important

- **Measurable Quality Gains:** Concrete feedback ("missing Rollback section", "unit test failed on empty input") reliably pushes drafts from 70% to 95%+ adherence.
- **Grounded Critique > Blind Self-Praise:** Pairing an LLM generator with **objective programmatic checks** (regex, JSON schema, compiler, tests) eliminates sycophantic "Looks great!" loops.
- **Cost-Effective Polish:** Only hard inputs run extra revision cycles; drafts that pass on attempt 1 exit immediately.

---

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **Generator** | Node that creates or revises the candidate artifact (`draft`). |
| **Critic / Evaluator** | Node that inspects `draft` and returns structured `score`, `passed`, and `feedback` items. |
| **Rubric** | Explicit, verifiable checklist used by the critic (avoid vague "make it better"). |
| **External Grounding** | Objective feedback from tests, compilers, linters, or schemas rather than LLM opinion alone. |
| **Best-Draft Tracking** | Keeping `(best_draft, best_score)` in state so a bad late revision never overwrites a stronger earlier draft. |
| **Convergence Guard** | Stop rule combining `passed`, `max_revisions`, and plateau detection. |

---

## 5. How It Works Internally

```text
Attempt 1:
  Generator -> "Updated search service. Everything is faster now."
  Critic    -> score=1/3 | passed=False | issues=["missing version tag", "missing rollback note"]

Attempt 2:
  Generator -> "Released search v2.4.1. Improved latency by 15%. Rollback: revert chart to v2.4.0."
  Critic    -> score=3/3 | passed=True  | issues=[]
  -> END (returns revision 2)
```

Notice how **specific, actionable issues** drive the revision instead of generic feedback like "improve tone."

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S(["START"]) --> G["generator<br/>Create or revise draft using critique"]
    G --> C["critic<br/>Evaluate against rubric / tests"]
    C --> D{"passed OR<br/>revision >= max_revisions?"}
    D -- "No (revise)" --> G
    D -- "Yes (accept best)" --> E(["END<br/>Return final draft"])
```

---

## 7. Important APIs, Classes, Methods & Parameters

### Current APIs (`langgraph>=1.0.0`, `langchain>=1.0.0`)

| API | Package | Purpose |
| :--- | :--- | :--- |
| `StateGraph(ReflectionState)` | `langgraph.graph` | Wires Generator ↔ Critic cycle with explicit rubric fields. |
| `Command(update=..., goto=...)` | `langgraph.types` | Cleanly lets `critic` either emit `passed=True` → `END` or emit `feedback` → `"generator"`. |
| `Annotated[list[str], operator.add]` | `typing` / `operator` | Keeps an audit trail of critique history across revisions. |
| `with_structured_output(CritiqueSchema)` | `BaseChatModel` | Enforces structured `{passed: bool, score: int, issues: list[str]}` from LLM critics. |

> **Deprecation Note:** `langgraph.prebuilt.create_react_agent` is deprecated in LangGraph v1. Build reflection loops directly with `StateGraph` (and embed `langchain.agents.create_agent` only if a node needs internal tool calling).

---

## 8. Syntax & Code Explanations

```python
class ReflectionState(TypedDict):
    topic: str
    draft: str
    issues: list[str]
    score: int
    max_score: int
    revision: int
    max_revisions: int
    history: Annotated[list[dict[str, Any]], operator.add]
```

Always check **both** `passed` **and** `revision >= max_revisions` inside the critic/router:
```python
if not issues or state["revision"] >= state["max_revisions"]:
    return Command(update={...}, goto=END)
return Command(update={...}, goto="generator")
```

---

## 9. Step-by-Step Implementation

1. Write a **concrete rubric** (start with deterministic checks whenever possible).
2. Define `ReflectionState` storing `draft`, `issues`, `score`, `revision`, `max_revisions`, and `history`.
3. Build `generator_node` that consumes `issues` when revising an earlier draft.
4. Build `critic_node` returning `Command[Literal["generator", "__end__"]]` with explicit `score` and actionable `issues`.
5. Track `history` (and optionally `best_draft`/`best_score`) so you can verify monotonic improvement in tests.

---

## 10. Practical Examples

See [code/01_agent_reflection.py](./code/01_agent_reflection.py). It implements an offline **Generator ↔ Critic** loop that iteratively improves a release note until it satisfies 3 concrete rubric checks:
1. Contains a semantic version tag (`vX.Y.Z`),
2. Contains a `Rollback:` note,
3. Meets minimum detail length (`>= 40` characters) and contains no hype/banned words (`"flawless"`).

Revision 1 intentionally fails 2 checks; the critic emits specific issues; Revision 2 fixes both and exits at `END` with `score == 3/3`.

---

## 11. Expected Output

*(Illustrative output — `langgraph` is not preinstalled in the audit environment; run locally with `langgraph>=1.0.0` to reproduce.)*

```text
Rev 1 | score=1/3 | issues=['missing semantic version (e.g., v2.4.1)', 'missing Rollback: instruction']
Rev 2 | score=3/3 | issues=[]

Final draft (rev 2): Released search v2.4.1 with query caching. Rollback: redeploy v2.4.0.
All assertions passed.
```

---

## 12. Real-World Applications

- **Code Generation:** Write code → run pytest/ruff → feed exact tracebacks back to generator → repeat up to 3×.
- **Compliance & Legal Drafting:** Draft memo → check mandatory disclosures & banned phrases → revise until clean.
- **SQL & Data Queries:** Generate SQL → run `EXPLAIN` / sandbox query → fix errors or missing filters.
- **Translation & Technical Writing:** Draft → critique terminology, tone, and completeness → refine.

---

## 13. Advantages & Limitations

**Advantages**
- Dramatically improves adherence to multi-constraint rubrics.
- Self-healing when backed by objective validators (tests, schemas, linters).
- Exits immediately when draft 1 is already strong.

**Limitations**
- Multiplies latency and token cost on failing drafts.
- **Pure LLM-as-self-critic** without external rubric or grounding often fails to catch factual hallucinations (it shares the generator's blind spots!).
- Late revisions can *regress* quality if you don't track `best_draft`.

---

## 14. Common Mistakes & Troubleshooting

1. **Vague critique prompts ("Is this good?"):** Produces unhelpful praise. Always supply a concrete, scored rubric.
2. **Same model with zero new info:** Asking the same LLM "check your work" rarely finds subtle errors unless given new context (tools, tests, checklist, or a stronger critic model).
3. **No `max_revisions` cap:** Turns an unreachable rubric into an infinite loop.
4. **Overwriting a great draft with a worse revision:** Always track `(best_draft, best_score)`.
5. **Passing full noisy history to generator:** Keep the revision prompt focused on `current draft` + `latest actionable issues`.

---

## 15. Best Practices

- **Put deterministic checks first** (cheaper, faster, zero hallucination) before calling an LLM critic.
- Give critics **concrete failure reasons** (not just pass/fail booleans).
- Cap `max_revisions` tightly (typically `2`–`3` revisions yield almost all the gain).
- Track `best_draft` and `best_score` across attempts.
- Log pass rate on revision 1 vs. revision 2+ to measure whether reflection is worth its cost.

---

## 16. Comparison with Related Concepts

| Pattern | Feedback Source | Purpose | Loop Direction |
| :--- | :--- | :--- | :--- |
| **ReAct (Lesson 02)** | External tool observations | Gather facts / take actions | LLM ↔ Tools |
| **Plan-and-Execute (Lesson 06)** | Completed step results | Adjust multi-step strategy | Executor ↔ Re-Planner |
| **Reflection (this lesson)** | Rubric / tests / critic | Improve *output quality* | Generator ↔ Critic |
| **Supervision (Lesson 09)** | Policy / router / human | Authorize & route tasks | Supervisor ↔ Workers |

---

## 17. Key Takeaways

1. Reflection works best when the critic has **explicit rubrics or objective external checks** (tests, schemas, linters).
2. Always combine **actionable feedback**, **`max_revisions`**, and **`best_draft` tracking**.
3. Keep revision loops short (`2`–`3` cycles) and measure whether draft quality actually improves over single-shot generation.

---

## 18. Interview Questions & Answers

**Q1: Why does "ask the LLM to double-check itself" often fail to improve accuracy?**
**A:** Without a concrete rubric, fresh external evidence (tests, search, schema validation), or a stronger critic model, the model suffers from the same blind spots and confirmation bias that produced the error.

**Q2: How do you decide `max_revisions` for an Evaluator-Optimizer loop?**
**A:** Empirically measure marginal pass-rate gain per revision on an eval set. Most tasks capture the bulk of quality improvement within 1–2 revisions, after which latency/cost rises while gains flatten or regress.

**Q3: Why should you track `best_draft` and `best_score` instead of always returning the latest draft?**
**A:** Iterative edits can fix issue A while accidentally breaking constraint B. Returning the highest-scoring draft guarantees monotonic quality when `max_revisions` expires.

**Q4: What is the benefit of running deterministic checks before an LLM critic?**
**A:** Programmatic checks (length, regex, JSON schema, compiler, unit tests) are instant, free, and 100% consistent. Running them first filters obvious defects before paying for an LLM critic call.

**Q5: How does Reflection differ from Plan-and-Execute?**
**A:** Plan-and-Execute decomposes a multi-step *task* into executable sub-actions and adapts the plan as observations arrive. Reflection iteratively polishes a *candidate output* against quality criteria until it meets the bar.

---

## 19. Official Documentation & References

- [LangGraph Workflows & Agents (Evaluator-Optimizer)](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents)
- [LangGraph Graph API (`StateGraph`, `Command`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1)
