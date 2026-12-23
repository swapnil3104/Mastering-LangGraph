# 🎼 Agent Orchestration in LangGraph

> **Module:** `10 — Multi-Agent Systems` | **Lesson:** `09 — Agent Orchestration`  
> **Runtime Target:** `langgraph >= 1.0.0`, `langchain >= 1.0.0`, `python >= 3.11`  
> **Repository Path:** `10-multi-agent-systems/09-agent-orchestration/notes.md`

---

## 1. Introduction

Real enterprise objectives rarely succeed in a single blind pass. A migration plan, incident postmortem, or quarterly business review unfolds across **dependent stages**: generate a plan, dispatch ready tasks (some in parallel, some sequentially), inspect outcomes, **replan** when an assumption breaks or a step fails, and enforce global **cost, retry, and deadline budgets**.

**Agent Orchestration** is the discipline of coordinating *plans, dependencies, execution waves, failure recovery, replanning, and termination* reliably across multiple agents.

---

## 2. What Is Agent Orchestration?

**Agent Orchestration** is a **control-plane layer** inside a LangGraph `StateGraph` that manages the full lifecycle of a multi-step goal:

1. **Plan:** Decompose the goal into explicit typed `PlanStep` items with `step_id`, `depends_on`, `owner`, and `status`.
2. **Schedule (DAG Wave Execution):** Find all `pending` steps whose `depends_on` prerequisites are `done` and dispatch them concurrently via `Send()` (or sequentially if order requires).
3. **Execute & Verify:** Each specialist runs its assigned step and reports `done` or `failed` with structured evidence.
4. **Replan (Bounded):** If a step fails or new facts invalidate remaining tasks, a `replanner` node adapts the remaining plan (up to `max_replans`).
5. **Terminate & Synthesize:** Stop cleanly on goal completion, budget exhaustion, unrecoverable dependency blockage, or cancellation flag.

---

## 3. Why It Is Important

- **Handles Complex Dependencies (DAGs):** Unlike simple flat `Send()` fan-out (which assumes all items are independent), a DAG orchestrator runs independent steps *in parallel* while honoring strict prerequisites (`C` waits for `A` and `B`).
- **Adapts to Surprises:** Plan-Execute-Replan recovers when step 2 discovers an API deprecation or missing credential instead of blindly executing stale steps 3–5.
- **Prevents Runaway Spend:** Centralized `token_budget` / `step_budget` / `max_replans` guards guarantee predictable operational bounds.
- **Clean Deadlock & Failure Detection:** Detects stalled plans (e.g., `pending` step depending on a `failed` prerequisite) immediately instead of spinning forever.

---

## 4. Core Concepts & Terminology

| Term | Meaning | LangGraph Primitive |
| :--- | :--- | :--- |
| **Plan-Execute-Replan** | Loop separating upfront planning from execution and adaptive revision | `planner -> scheduler/executor -> replanner` |
| **Task DAG** | Directed Acyclic Graph of `PlanStep` items linked by `depends_on` IDs | `list[PlanStep]` in state |
| **Ready Wave** | Subset of `pending` steps whose dependencies are all `done` | Pure helper `get_ready_steps(plan)` |
| **Replan Budget** | Hard ceiling on how many times the plan may be rewritten | `replan_count` / `max_replans` |
| **Dependency Deadlock / Blocked Step** | Pending step waiting on a `failed` prerequisite | Detected explicitly → replan or graceful abort |
| **Cancellation / Kill Switch** | State flag allowing clean early shutdown mid-orchestration | `cancelled: bool` checked at every scheduler tick |
| **Durable Resume** | Resuming an interrupted multi-wave plan from last committed superstep | Checkpointer (`InMemorySaver` / Postgres) |

---

## 5. How It Works Internally

A DAG Plan-Execute-Replan graph runs in discrete **orchestration waves**:

1. **`planner`:** Produces an ordered list of typed `PlanStep` records with explicit `depends_on` links (e.g., `s1: gather_schema`, `s2: check_permissions`, `s3: run_migration (depends on s1, s2)`).
2. **`scheduler`:** Checks **termination guards first** (`cancelled`, `replan_count > max_replans`, all steps `done`, or no ready steps remaining).
   - If ready steps exist → emits `[Send("execute_step", {"step": s}) for s in ready_steps]` to run the entire wave **in parallel**!
   - If a step failed and `replan_count < max_replans` → routes to `replanner` to insert a workaround or skip optional steps.
   - If all steps finished or unrecoverable blockage occurred → routes to `synthesizer` → `END`.
3. **`execute_step`:** Runs the assigned specialist for one `PlanStep` and emits an updated `PlanStep` into a pure keyed reducer (`merge_steps_by_id`).
4. **Loop back to `scheduler`** until completion or guard stop.

```python
# Core DAG readiness rule (pure, deterministic, easy to unit test):
def get_ready_steps(steps: list[PlanStep]) -> list[PlanStep]:
    done_ids = {s["step_id"] for s in steps if s["status"] == "done"}
    return [
        s
        for s in steps
        if s["status"] == "pending" and all(dep in done_ids for dep in s["depends_on"])
    ]
```

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TB
    START((START)) --> PLAN["Planner Node\n(Builds Typed Task DAG)"]
    PLAN --> SCHED{"Scheduler\n(Guards + Ready Wave)"}
    SCHED -->|"Wave ready:\nSend() parallel"| EX["Step Executor\n(Runs Specialist Owner)"]
    EX -->|"merge_steps_by_id"| SCHED
    SCHED -->|"Step failed &\nreplan_count < max"| REP["Replanner Node\n(Adapt / Add Recovery)"]
    REP -->|"Updated DAG"| SCHED
    SCHED -->|"All done / blocked /\ncancelled / budget hit"| SYN["Final Synthesizer"]
    SYN --> END((END))
```

---

## 7. Important APIs, Classes, Methods & Parameters

| API / Import | Role in Orchestration |
| :--- | :--- |
| `from langgraph.types import Send, Command` | `Send` launches parallel ready waves; `Command` drives planner/replanner/scheduler transitions. |
| `Annotated[list[PlanStep], merge_steps_by_id]` | Pure keyed reducer updating individual step statuses safely across parallel wave writes. |
| `from langgraph.checkpoint.memory import InMemorySaver` | Checkpoints completed waves so long-running plans can resume after restarts or HITL pauses. |
| `from langgraph.types import RetryPolicy` | Optional node-level automatic retry policy for transient tool/LLM failures. |
| `config={"recursion_limit": N, "max_concurrency": K}` | Caps total supersteps and concurrent wave workers. |
| `from langchain.agents import create_agent` | Modern (`>= 1.0.0`) executor agent factory inside individual specialist step runners. |

---

## 8. Syntax & Code Explanations

### 8.1 Typed `PlanStep` + Keyed Upsert Reducer

```python
from typing import Literal, TypedDict

StepStatus = Literal["pending", "done", "failed", "skipped"]

class PlanStep(TypedDict):
    step_id: str
    owner: str
    action: str
    depends_on: list[str]
    status: StepStatus
    result: str

def merge_steps_by_id(
    existing: list[PlanStep],
    incoming: list[PlanStep],
) -> list[PlanStep]:
    """Pure upsert reducer preserving plan order while allowing status updates."""
    by_id = {s["step_id"]: s for s in existing}
    for step in incoming:
        by_id[step["step_id"]] = step
    return list(by_id.values())
```

### 8.2 Safe Replanner Guard & Cycle Check

```python
def has_dependency_cycle(steps: list[PlanStep]) -> bool:
    """Detect invalid cycles in a DAG plan before scheduling."""
    graph = {s["step_id"]: s["depends_on"] for s in steps}
    visiting: set[str] = set()
    visited: set[str] = set()

    def dfs(node: str) -> bool:
        if node in visiting:
            return True
        if node in visited:
            return False
        visiting.add(node)
        for dep in graph.get(node, []):
            if dfs(dep):
                return True
        visiting.remove(node)
        visited.add(node)
        return False

    return any(dfs(sid) for sid in graph)
```

---

## 9. Step-by-Step Implementation

1. **Design `PlanStep` and `merge_steps_by_id`** so parallel wave completions update statuses cleanly without overwriting sibling steps.
2. **Write pure DAG helpers** (`get_ready_steps`, `has_dependency_cycle`, `detect_blocked`) and test them standalone.
3. **Implement `planner`** producing a clean initial DAG (validating zero cycles before running!).
4. **Implement `scheduler`** enforcing `cancelled`, `max_waves`, `max_replans`, ready-wave `Send()`, and failed-step replanning.
5. **Implement `execute_step`** dispatching to the step's `owner` specialist and isolating exceptions as `status="failed"`.
6. **Implement `replanner`** to rewrite or insert recovery steps (bounded by `max_replans`).
7. **Synthesize clearly**, reporting completed, recovered, skipped, and blocked steps transparently.

---

## 10. Practical Examples

See [code/01_agent_orchestration.py](./code/01_agent_orchestration.py) for a complete runnable offline DAG **Plan-Execute-Replan** orchestrator featuring:
- Wave 1 running `s1` (schema) and `s2` (auth) **in parallel via `Send()`**.
- Wave 2 hitting a simulated failure on `s3` (external sync).
- Automatic **replan** replacing failed `s3` with a fallback step `s3_fallback` (`replan_count=1`).
- Wave 3 executing `s4` (final report) once `s3_fallback` completes.
- Cycle validation + `cancelled=True` early abort test!

---

## 11. Expected Output

Running `python 10-multi-agent-systems/09-agent-orchestration/code/01_agent_orchestration.py` with `langgraph >= 1.0.0` installed produces output similar to the following *(illustrative — `langgraph` is not preinstalled in this audit environment)*:

```text
=== Agent Orchestration (Plan-Execute-Replan DAG) Demo (Offline) ===
Waves executed: 4 | Replans used: 1
Plan outcomes:
- [s1] done    | schema: 12 tables validated
- [s2] done    | auth: RBAC roles verified
- [s3] skipped | replaced by s3_fallback after transient error
- [s3_fallback] done | fallback: cached snapshot loaded
- [s4] done    | reporter: migration readiness brief complete

Cancelled run status: aborted cleanly before dispatching wave 1
All assertions passed.
```

---

## 12. Real-World Applications

- **Automated Data Migrations & ETL Ops:** Parallel pre-flight checks → gated migration → rollback/replan on anomaly → summary report.
- **Software Refactoring Agents:** Plan module changes → edit independent files in parallel → run tests → replan fixes for failing suites.
- **Deep Research Pipelines:** Generate research outline → fan out independent sub-queries → detect evidence gaps → replan follow-up queries → write report.
- **Enterprise Release Orchestration:** Coordinate build, security scan, QA smoke test, changelog drafting, and HITL go/no-go gate.

---

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Maximizes parallelism while honoring strict task dependencies | Higher orchestration complexity than flat supervisor or fixed chain |
| Resilient to mid-flight surprises via bounded replanning | Poorly constrained replanners can churn infinitely (`max_replans` essential) |
| Transparent progress tracking (`pending/done/failed/skipped`) | LLM-generated DAGs may contain subtle cycles (must validate!) |

---

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| **No cycle validation on LLM-generated plans** | Ready wave is empty immediately; plan stalls forever | Run `has_dependency_cycle(plan)` before scheduling. |
| **Unbounded replanning** | Replanner endlessly rewrites failing steps burning budget | Track `replan_count` / `max_replans` and stop gracefully with partial report. |
| **Using `operator.add` instead of upsert reducer for `PlanStep`** | Duplicate `s1` entries (both `pending` and `done`) | Key updates by `step_id` in `merge_steps_by_id`. |
| **Ignoring `blocked` steps** | Step `s4` waits forever on failed `s3` | Treat failed deps with exhausted replans as terminal blockage → `synthesizer`. |
| **Forgetting checkpointing on long plans** | Crash at wave 4 forces re-running waves 1–3 | Compile with checkpointer (`InMemorySaver` dev / Postgres prod). |

---

## 15. Best Practices

1. **Validate every generated DAG** for cycles and unknown `depends_on` IDs before running wave 1.
2. **Keep replanning surgical** — preserve already `done` steps rather than throwing away completed work!
3. **Separate scheduling (deterministic Python) from planning (LLM)** so readiness logic is 100% predictable and unit-testable.
4. **Support a `cancelled` flag** for user aborts and timeout monitors.
5. **Pair `RetryPolicy` (transient glitches) with Replanning (structural blockers)** — don't waste a replan call on a 1-second HTTP blip.

---

## 16. Comparison with Related Concepts

| Pattern | Handles Dependencies | Parallel Ready Waves | Mid-Flight Adaptation |
| :--- | :---: | :---: | :---: |
| **Plan-Execute-Replan DAG (`09`)** | Yes (explicit `depends_on`) | Yes (`Send`) | Yes (bounded `replanner`) |
| **Dynamic `Send()` Map-Reduce (`07`)** | No (flat independent items) | Yes (`Send`) | Usually no |
| **Supervisor Pattern (`02`)** | Implicit (LLM picks next) | Usually 1 worker/turn | Yes (per-turn routing) |
| **Prompt Chaining** | Fixed linear order | No | No |

---

## 17. Key Takeaways

- **Agent Orchestration** combines **typed task DAGs**, **parallel ready-wave `Send()` dispatch**, **upsert reducers**, **bounded replanning**, and **hard stop guards**.
- Keep scheduling deterministic in Python and reserve LLM reasoning for **planning, executing ambiguous steps, and replanning**.
- Always check for **dependency cycles**, **blocked steps**, **`cancelled` flags**, and **`max_replans`**.

---

## 18. Interview Questions & Answers

1. **Q: How is a DAG Orchestrator different from a standard ReAct or Supervisor loop?**  
   **A:** A standard ReAct or Supervisor loop chooses *one* next action reactively without an explicit multi-step dependency graph. A DAG Orchestrator explicitly models `PlanStep` items and `depends_on` edges, letting it dispatch independent ready tasks **in parallel via `Send()`**, preserve completed work, detect deadlocks, and perform surgical replanning on failures.

2. **Q: Why must you validate LLM-generated plans before executing them?**  
   **A:** LLMs can hallucinate nonexistent `depends_on` IDs, assign unknown owner roles, or introduce circular dependencies (`A -> B -> A`). Running pure validation (`has_dependency_cycle` + ID/owner checks) catches invalid plans immediately at zero execution cost.

3. **Q: When should you use a retry vs. invoking the replanner?**  
   **A:** Use a node-level `RetryPolicy` (with backoff) for transient infrastructure glitches (timeouts, HTTP 429/503). Reserve the **replanner** for semantic or structural failures (missing data, deprecated API, failed prerequisite) where repeating the exact same step will fail again.

4. **Q: Why does `PlanStep` state require a keyed upsert reducer (`merge_steps_by_id`) rather than `operator.add`?**  
   **A:** `operator.add` appends a second copy of `s1` (`status="done"`) alongside the old `pending` copy, breaking readiness queries. A keyed upsert reducer cleanly replaces `s1` in place immutably across concurrent wave completions.

5. **Q: How do you make a long-running orchestrated workflow resilient to process crashes?**  
   **A:** Compile the graph with a durable checkpointer (e.g., Postgres in production, `InMemorySaver` in tests) and ensure side-effecting step executors are **idempotent** so resuming from the last committed superstep does not duplicate completed actions.

---

## 19. Official Documentation & References

- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Graph API (`Send`, `Command`, Reducers)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview (Durability & Checkpointing)](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangChain Multi-Agent Overview](https://docs.langchain.com/oss/python/langchain/multi-agent)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
