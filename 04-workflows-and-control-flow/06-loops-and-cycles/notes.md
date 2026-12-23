# Notes — Loops and Cycles

> Module: **04 — Workflows & Control Flow** | Subtopic: **06 — Loops and Cycles**

---

## 1. Introduction

Great outputs are rarely produced on the first try. Code needs linting and fixing; SQL queries need validation and repair; summaries need critique and tightening; agents need to call a tool, inspect the result, and decide whether to call another tool.

Unlike DAG-only workflow engines that forbid backward edges, **LangGraph natively supports cycles**. Loops let you express self-correction, bounded retries, and iterative refinement directly in the graph while maintaining full observability, checkpointing, and hard safety limits.

---

## 2. What Is the Concept?

A **cycle** in LangGraph is a directed path that revisits an earlier node—typically via a conditional edge:

```
generate -> evaluate --(needs_revision AND attempts < max_attempts)--> refine -> evaluate
                     --(passed OR attempts >= max_attempts)--> END
```

Every production-safe cycle needs **two layers of termination**:
1. **Business-level exit (primary):** A conditional edge checking `passed` **or** `attempts >= max_attempts`, returning a clean best-effort output when the budget is exhausted.
2. **Runtime guardrail (safety net):** LangGraph's `recursion_limit` (default `25` supersteps per `invoke()`), which raises `GraphRecursionError` if a bug ever traps execution in a runaway loop.

---

## 3. Why It Is Important

- **Enables true agentic behavior:** Both the **ReAct tool-calling loop** and the **Evaluator-Optimizer** workflow rely on controlled cycles.
- **Improves output quality iteratively:** Generating → critiquing → refining often bridges the gap between mediocre first drafts and production-grade results.
- **Controls cost & latency:** Explicit `max_attempts` caps prevent runaway API bills when an input is fundamentally unsolvable.
- **Clear failure diagnostics:** Per-iteration checkpoints and `history` reducers let you inspect *why* iteration 2 failed and whether iteration 3 improved or regressed.

---

## 4. Core Concepts & Terminology

| Term | Meaning |
| :--- | :--- |
| **Cycle (Backward Edge)** | Edge routing from a downstream node back to an ancestor node already executed in the same run. |
| **Loop State / Counter** | Integer field (`attempts`) incremented monotonically inside the loop body on every pass. |
| **Dual Exit Condition** | Exiting gracefully when **either** `quality_passed` is `True` **or** `attempts >= max_attempts`. |
| **`recursion_limit`** | `RunnableConfig` setting capping the maximum number of Pregel supersteps (default `25`). |
| **`GraphRecursionError`** | Exception (`langgraph.errors.GraphRecursionError`) raised when a run hits `recursion_limit` before reaching `END`. |
| **Feedback Channel** | Reducer-backed list storing critique notes from each pass so the refiner avoids repeating mistakes. |
| **Convergence / Stagnation** | Detecting that two consecutive iterations produced identical output or no score improvement and exiting early. |

---

## 5. How It Works Internally

In LangGraph's Pregel runtime, **every node execution wave counts as one superstep** against `recursion_limit`:

Suppose `generate` runs once (step 1), then `evaluate` (step 2), then `refine` (step 3), then `evaluate` (step 4), then `refine` (step 5), then `evaluate` (step 6):
- Total supersteps = `1 + 2 * (revisions) + 1 = 2 + 2 * revisions`.
- With `max_attempts = 3` (1 initial draft + 2 refinements): total supersteps = `6`.
- If you pass `config={"recursion_limit": 4}` on that run, LangGraph executes 4 supersteps and then raises `GraphRecursionError` *even though* `max_attempts` was only 3!

Important subtlety: **Always set `recursion_limit` strictly greater than the worst-case number of supersteps** required by your normal loop (`recursion_limit >= setup_steps + nodes_per_loop * max_iterations + teardown_steps + buffer`).

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S(["START"]) --> D["draft_or_refine<br/>(increments attempts)"]
    D --> EV["evaluate_draft<br/>(sets score, passed, critique)"]
    EV -->|"passed == True"| FIN["finalize_success"]
    EV -->|"passed == False & attempts < max_attempts"| D
    EV -->|"passed == False & attempts >= max_attempts"| ESC["finalize_max_attempts"]
    FIN --> E(["END"])
    ESC --> E
```

Notice how clean the **three-way** exit after `evaluate_draft` is:
- Success → `finalize_success`
- Retryable failure → loop back to `draft_or_refine`
- Exhausted budget → `finalize_max_attempts` (returns best draft + warning instead of crashing!)

---

## 7. Important APIs, Classes, Methods & Parameters

### Setting `recursion_limit` at Runtime
```python
from langgraph.errors import GraphRecursionError

try:
    result = graph.invoke(
        initial_state,
        config={"recursion_limit": 12},
    )
except GraphRecursionError as exc:
    # Handle runaway loop cleanly (log, alert, return fallback)
    print(f"Stopped at recursion limit: {exc}")
```

### Bounded Loop Router Pattern
```python
from typing import Literal

def route_after_eval(state: LoopState) -> Literal["accept", "refine", "max_attempts"]:
    if state["passed"]:
        return "accept"
    if state["attempts"] >= state["max_attempts"]:
        return "max_attempts"
    return "refine"
```

---

## 8. Syntax & Code Explanations

### Always Increment the Counter Inside the Worker Node
```python
def draft_or_refine(state: LoopState) -> dict[str, object]:
    attempt = state["attempts"] + 1
    if attempt == 1:
        draft = f"Draft: {state['topic']}"
    else:
        # Apply critique from the previous evaluation pass.
        draft = _apply_refinement(state["draft"], state["last_feedback"])
    return {
        "draft": draft,
        "attempts": attempt,
        "trace": [f"draft#{attempt}"],
    }
```
Why increment inside `draft_or_refine` (not inside the router)? Because routers **cannot** update state, and keeping the counter increment next to the work guarantees every executed attempt is counted once.

### Accumulating Feedback History Safely
```python
feedback_log: Annotated[list[str], operator.add]
```
Storing all critiques lets the refiner see *every* constraint so fixing issue #2 doesn't accidentally undo the fix for issue #1!

---

## 9. Step-by-Step Implementation

1. **Define explicit loop state:** `attempts: int`, `max_attempts: int`, `passed: bool`, `score: int`, `last_feedback: str`, `feedback_log: Annotated[list[str], operator.add]`, and `status: str`.
2. **Write the generator/refiner node:** Increments `attempts`, creates initial draft when `attempts == 1`, or applies feedback on subsequent passes.
3. **Write the evaluator node:** Deterministically scores the draft, sets `passed`, and produces actionable `last_feedback`.
4. **Write a pure three-way router:** `"accept"` (passed) → `"refine"` (budget left) → `"max_attempts"` (budget exhausted).
5. **Wire the backward edge** inside `path_map`: `{"accept": "finalize", "refine": "draft_or_refine", "max_attempts": "finalize"}`.
6. **Configure `recursion_limit`** safely above the worst-case superstep count, and verify both normal exit and `GraphRecursionError` handling in tests.

---

## 10. Practical Examples (`langgraph>=1.0.0`)

See the full runnable offline example in [code/01_loops_and_cycles.py](./code/01_loops_and_cycles.py). It demonstrates:
1. A document draft that fails missing-section checks on attempts 1 and 2, then passes on attempt 3.
2. An impossible requirement that exits gracefully via `"max_attempts"` instead of crashing.
3. Deliberately setting `recursion_limit=3` to demonstrate catching `GraphRecursionError`.

---

## 11. Expected Output

> **Note:** Output below is **illustrative** (`langgraph` is not preinstalled in the audit environment; run `python code/01_loops_and_cycles.py` with `langgraph>=1.0.0` to observe live output).

```text
=== Bounded Cycle Results ===
  [converges]    status=PASSED       attempts=3/4 | trace=['draft_or_refine', 'evaluate', 'draft_or_refine', 'evaluate', 'draft_or_refine', 'evaluate', 'finalize']
  [max_attempts] status=MAX_ATTEMPTS attempts=3/3 | trace=['draft_or_refine', 'evaluate', 'draft_or_refine', 'evaluate', 'draft_or_refine', 'evaluate', 'finalize']
  [recursion]    Caught GraphRecursionError as expected at recursion_limit=3

All assertions passed.
```

---

## 12. Real-World Applications

- **Code generation & self-repair:** `write_code -> run_tests -> (if fail & tries < 3) fix_code -> run_tests`.
- **Text-to-SQL correction:** `generate_sql -> dry_run_explain -> (if syntax error) repair_sql`.
- **ReAct agent loops:** `reason -> tool_call -> observe -> reason ... -> final_answer`.
- **Editorial polish (Evaluator-Optimizer):** `draft -> rubric_critique -> revise` until readability and citation checks pass.
- **Transient API retries:** Loop back on retryable errors with attempt counter and jitter/backoff metadata.

---

## 13. Advantages & Limitations

### Advantages
- **Iterative quality gains:** Catches and fixes errors that single-pass pipelines miss.
- **Self-contained control flow:** No awkward external `while` loops breaking checkpointing and streaming.
- **Predictable worst-case budget:** Dual termination (`max_attempts` + `recursion_limit`) bounds cost and latency.

### Limitations
- **Higher latency & cost:** Each iteration multiplies node executions and token usage.
- **Oscillation / regression risk:** An evaluator and refiner can ping-pong or make a good draft worse unless you track `best_draft` / `best_score` or stagnation.
- **Unbounded if carelessly coded:** Missing `attempts` increments or unreachable exit branches will hit `GraphRecursionError`.

---

## 14. Common Mistakes & Troubleshooting

1. **Forgetting to increment `attempts`:**
   - Results in an infinite loop terminating with `GraphRecursionError` when `recursion_limit` is hit.
2. **Off-by-one between `attempts < max_attempts` and `attempts <= max_attempts`:**
   - Always check whether `attempts` starts at `0` and is incremented *before* `evaluate`. With pre-increment (`attempt = state["attempts"] + 1`), `attempts >= max_attempts` runs **exactly** `max_attempts` total evaluations.
3. **Confusing `max_attempts` with `recursion_limit`:**
   - `recursion_limit` counts **total supersteps** (every node visit), NOT loop iterations! A 2-node loop running 5 times uses `10+` supersteps.
4. **Discarding earlier feedback on iteration 3:**
   - If the refiner only sees the single latest critique, it may fix bug B while re-introducing bug A. Pass the accumulated checklist/feedback log.
5. **No best-so-far tracking:**
   - If attempt 2 scores `8/10` and attempt 3 regresses to `6/10`, returning the *latest* draft degrades quality. Store `best_draft` and `best_score` in state.

---

## 15. Best Practices

- **Always combine a graceful `max_attempts` exit with a defensive `recursion_limit`.**
- **Return structured, actionable critique** (specific missing requirements, exact error message), not vague "try again".
- **Track `best_draft` + `best_score`** when optimizing non-deterministic LLM outputs.
- **Add stagnation detection** (exit early if `new_draft == prev_draft` or score did not improve for *k* steps).
- **Keep `attempts` and `max_attempts` visible in output metadata** for monitoring loop health in production.

---

## 16. Comparison with Related Concepts

| Pattern | Visits Same Node > Once? | Typical Exit | Best Used When |
| :--- | :---: | :--- | :--- |
| **Sequential Workflow** | No | After last node | Fixed one-pass transformation |
| **Conditional Workflow** | No | Branch to `END` | One-shot decision without retries |
| **Loops & Cycles** | **Yes** | Quality met OR `max_attempts` | Iterative refinement, self-repair, ReAct tool loops |
| **`Command` Loop** | Yes | `Command(goto=...)` | Combining counter update & back-edge inside one node (see [08-command-api](../08-command-api/README.md)) |

---

## 17. Key Takeaways

- LangGraph supports cyclic workflows natively using backward edges from `add_conditional_edges`.
- Every loop requires **both** a business exit (`passed OR attempts >= max_attempts`) **and** a runtime cap (`recursion_limit`).
- `recursion_limit` counts **supersteps**, not iterations—size it accordingly with safety headroom.
- Persist accumulated feedback and (for LLM optimization) `best_draft` to prevent regressions and oscillation.
- Prefer graceful `"max_attempts"` finalization over relying on `GraphRecursionError` for normal control flow.

---

## 18. Interview Questions & Answers

**Q1. What is the default `recursion_limit` in LangGraph, and what does it actually count?**  
The default `recursion_limit` is `25`. It counts **Pregel supersteps executed** in the graph invocation—not the number of loop iterations. A 3-node loop running 5 times consumes at least `15` supersteps plus any setup/finalization steps.

**Q2. Why shouldn't you rely solely on `GraphRecursionError` to terminate a refinement loop?**  
`GraphRecursionError` is an emergency safety exception that aborts execution without running finalization nodes. A graceful `attempts >= max_attempts` branch lets the graph finalize cleanly, preserve the best draft, attach metadata, and return a useful response.

**Q3. Where should you increment the retry/attempt counter in a cyclic graph?**  
Inside the worker/generator node itself (returning `{"attempts": state["attempts"] + 1}`), never inside the conditional routing function (which cannot update state).

**Q4. How do you prevent an iterative refiner from oscillating or returning a worse draft on its final attempt?**  
Track `best_score` and `best_draft` in state, pass accumulated feedback so previously fixed issues stay fixed, and add early exit when output stagnates (`new_draft == previous_draft`).

**Q5. How is a `for` loop over a known list different from a graph cycle?**  
A cycle repeats sequentially with feedback between passes (iteration *k+1* depends on iteration *k*). Processing *N* independent items in parallel is better modeled with `Send` map-reduce ([09-send-api-and-map-reduce](../09-send-api-and-map-reduce/README.md)), which runs all *N* items in one superstep instead of *N* loop iterations.

---

## 19. Official Documentation & References

- [LangGraph Graph API — Use Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Graph API — Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Workflows and Agents Guide — Evaluator-Optimizer](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
