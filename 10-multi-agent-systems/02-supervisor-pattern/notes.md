# 🧑‍💼 Supervisor Pattern in LangGraph

> **Module:** `10 — Multi-Agent Systems` | **Lesson:** `02 — Supervisor Pattern`  
> **Runtime Target:** `langgraph >= 1.0.0`, `langchain >= 1.0.0`, `python >= 3.11`  
> **Repository Path:** `10-multi-agent-systems/02-supervisor-pattern/notes.md`

---

## 1. Introduction

In real-world enterprise AI applications, tasks rarely fit cleanly into a single linear pipeline. A user request might require querying a SQL database, checking policy documentation, running calculations, and drafting a summary — in an order that depends on intermediate findings.

The **Supervisor Pattern** introduces a **central coordinator node** (the *supervisor*) that interprets the overall goal, inspects progress so far, delegates discrete subtasks to **specialist worker agents**, reviews worker outputs, and decides whether to delegate again or synthesize the final response.

---

## 2. What Is the Supervisor Pattern?

The **Supervisor Pattern** is a **hub-and-spoke** multi-agent topology in which:

- **One Supervisor** owns the global plan, routing decisions, termination criteria, and final synthesis.
- **Multiple Specialist Workers** each own a narrow domain, prompt, and toolset — and **always report back to the supervisor** (never directly to each other).

In LangGraph, there are two idiomatic ways to implement it:

1. **Router / Command Supervisor (`StateGraph` + `Command`):** The supervisor node outputs a structured decision (`next_agent: Literal["research", "math", "writer", "FINISH"]`, optional `task_brief`) and returns `Command(update=..., goto=next_agent)`. Each worker finishes and returns control to `"supervisor"`.
2. **Tool-Calling Subagent Supervisor (`create_agent` + `@tool` wrappers):** A LangChain v1 agent created via `from langchain.agents import create_agent` calls specialist subagents wrapped as tools. Each tool invokes the subagent subgraph on an isolated input, returning only its final distilled answer to the supervisor's context window.

---

## 3. Why It Is Important

- **Single Point of Control & Auditability:** Every routing decision, retry, and termination passes through one observable node.
- **Strict Context Isolation:** Specialist workers can execute 10 noisy tool calls internally while returning only a compact summary to the supervisor.
- **Easy Compliance & Guardrails:** Policy checks, HITL `interrupt()` approvals, cost ceilings, and PII redaction live in one place rather than being duplicated across every peer.
- **Independent Worker Testing:** You can unit-test the `sql_worker` or `research_worker` in isolation with fixed state fixtures before wiring it into the supervisor.
- **Model Tiering:** Run a fast, structured-output model (or deterministic rules for known routes) in the supervisor while giving heavyweight reasoning models only to hard workers.

---

## 4. Core Concepts & Terminology

| Term | Meaning in Supervisor Pattern | LangGraph Primitive |
| :--- | :--- | :--- |
| **Supervisor** | Central decision-maker that selects the next worker or `FINISH` | Node returning `Command[Literal[...]]` or `create_agent` |
| **Worker / Specialist** | Domain-scoped agent/subgraph executing a single assigned subtask | Graph node, compiled subgraph, or `@tool` wrapper |
| **Structured Routing** | Constraining supervisor output to valid worker names + task instructions | Pydantic schema / `TypedDict` + `with_structured_output` |
| **Hub-and-Spoke** | Topology where all edges connect Supervisor ↔ Worker (no Worker ↔ Worker) | `Command(goto=worker)` and `add_edge(worker, "supervisor")` |
| **Task Brief** | Explicit instruction slice passed from supervisor to the chosen worker | Field in state (e.g., `active_task`) or tool argument |
| **Completion Contract** | Structured signal indicating worker success, artifacts, or failure | Typed dict appended via `Annotated[list[...], operator.add]` |
| **Step / Hop Guard** | Hard ceiling on supervisor turns preventing infinite delegation loops | `step_count` / `max_steps` + `recursion_limit` |
| **Subagent-as-Tool** | Pattern where the supervisor calls workers via standard tool calling | `@tool` invoking `worker_graph.invoke(...)` |

---

## 5. How It Works Internally

During each LangGraph **superstep**, execution alternates between the supervisor and a single chosen worker (or parallel workers when combined with `Send`):

1. **Superstep 1 (`supervisor`):** Reads current `goal`, `completed_steps`, `worker_results`, and `step_count`. Checks hard guards (`step_count >= max_steps`). Produces `next_worker` and `active_task`, increments `step_count`, and returns `Command(update=..., goto=next_worker)`.
2. **Superstep 2 (`worker_x`):** Reads `active_task` (and only the scoped context it needs). Executes its domain logic or internal ReAct loop. Writes a compact structured record into `worker_results` (via pure reducer) and marks its capability in `completed_steps`. Returns `Command(update=..., goto="supervisor")` or follows a static edge back to `"supervisor"`.
3. **Superstep 3+:** Loop repeats until all required subtasks are satisfied, an unrecoverable error occurs, or `max_steps` is hit.
4. **Finalization (`synthesizer` or `FINISH`):** Supervisor routes to a dedicated `synthesizer` node (recommended for clean separation of routing vs. prose generation) which assembles the final answer and routes to `END`.

```python
# Why return a dedicated "synthesizer" node instead of generating prose inside supervisor?
# - Routing uses cheap structured output (next_worker, task_brief, rationale).
# - Final synthesis uses a prose-tuned prompt without tool/routing schema noise.
```

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TB
    START((START)) --> SUP["Supervisor Node\n(Structured Router + Guards)"]
    SUP -->|"Command(goto='researcher')"| R["Research Worker\n(Scoped Search Tools)"]
    SUP -->|"Command(goto='analyst')"| A["Analyst Worker\n(Calc / Data Tools)"]
    SUP -->|"Command(goto='writer')"| W["Writer Worker\n(Drafting Prompt)"]
    R -->|"Compact Result"| SUP
    A -->|"Compact Result"| SUP
    W -->|"Compact Result"| SUP
    SUP -->|"All tasks done or max_steps"| SYN["Synthesizer Node"]
    SYN --> END((END))
```

### Alternative: Subagent-as-Tool Architecture

```mermaid
flowchart LR
    U["User Prompt"] --> SUP["Supervisor Agent\n(create_agent)"]
    SUP -->|"tool call: call_researcher(query)"| RT["@tool -> researcher_graph.invoke(...)"]
    SUP -->|"tool call: call_analyst(data)"| AT["@tool -> analyst_graph.invoke(...)"]
    RT -->|"summary str"| SUP
    AT -->|"metrics str"| SUP
    SUP --> OUT["Final Answer"]
```

---

## 7. Important APIs, Classes, Methods & Parameters

| API / Import | Key Parameters & Role |
| :--- | :--- |
| `from langgraph.graph import StateGraph, START, END` | Defines the typed state schema, nodes, and hub-and-spoke edges. |
| `from langgraph.types import Command` | `Command(update={...}, goto="worker" \| END)` — atomically updates state and routes. |
| `Command[Literal["researcher", "analyst", "synthesizer"]]` | Return type hint enabling LangGraph to draw conditional edges in Mermaid/Studio graphs. |
| `Annotated[list[T], operator.add]` | Pure reducer letting multiple worker turns append results without overwriting prior turns. |
| `from langchain.agents import create_agent` | Current (`>= 1.0.0`) factory for LLM tool-calling supervisor and workers (replaces `langgraph.prebuilt.create_react_agent`). |
| `config={"recursion_limit": N}` | Runtime safety ceiling guarding against accidental cycles (`GraphRecursionError`). |
| `from langgraph.checkpoint.memory import InMemorySaver` | Checkpointer enabling durable multi-turn supervisor sessions and HITL pause/resume. |
| `context_schema=AppContext` | Injects immutable runtime deps (DB pools, feature flags, allowed workers) via `Runtime[AppContext]` without polluting checkpoints. |

---

## 8. Syntax & Code Explanations

### 8.1 Typed State + Structured Decision Schema

```python
from typing import Annotated, Literal, TypedDict
import operator
from langgraph.types import Command

WorkerName = Literal["researcher", "analyst", "writer", "synthesizer"]

class WorkerResult(TypedDict):
    worker: str
    status: Literal["ok", "error"]
    summary: str

class SupervisorState(TypedDict):
    request: str
    required_workers: list[str]
    completed_workers: Annotated[list[str], operator.add]
    active_task: str
    worker_results: Annotated[list[WorkerResult], operator.add]
    final_answer: str
    step_count: int
    max_steps: int
    route_log: Annotated[list[str], operator.add]
```

**Why every field matters:**
- `completed_workers` gives the supervisor deterministic visibility into progress instead of guessing from long message prose.
- `active_task` passes a crisp task brief rather than making the worker re-interpret the entire history.
- `step_count` and `max_steps` enforce a **hard state-level termination rule** independent of LLM compliance.

### 8.2 Atomic Supervisor Routing with `Command`

```python
def supervisor_node(state: SupervisorState) -> Command[WorkerName]:
    if state["step_count"] >= state["max_steps"]:
        return Command(
            update={"route_log": ["supervisor:max_steps->synthesizer"]},
            goto="synthesizer",
        )
    pending = [w for w in state["required_workers"] if w not in state["completed_workers"]]
    if not pending:
        return Command(
            update={"route_log": ["supervisor:complete->synthesizer"]},
            goto="synthesizer",
        )
    next_worker = pending[0]
    return Command(
        update={
            "active_task": f"Handle {next_worker} slice for: {state['request']}",
            "step_count": state["step_count"] + 1,
            "route_log": [f"supervisor->{next_worker}"],
        },
        goto=next_worker,
    )
```

---

## 9. Step-by-Step Implementation

1. **Define the worker roster** — give each worker a mutually exclusive responsibility (e.g., *researcher* gathers facts, *analyst* computes metrics, *writer* drafts copy).
2. **Design the state contract** — separate `active_task` (current brief), `worker_results` (distilled artifacts via reducer), and `route_log` (observability).
3. **Implement workers first** — return compact `WorkerResult` dicts and never dump raw tool JSON into parent state.
4. **Add the supervisor router** — evaluate stop conditions *before* calling an LLM router (`max_steps`, fatal error flags, missing inputs).
5. **Add a dedicated synthesizer node** — compile final output cleanly from `worker_results`.
6. **Wire edges** — `START → supervisor`, each worker `→ supervisor`, `synthesizer → END`, and annotate supervisor return type with `Command[Literal[...]]`.
7. **Test three cases** — normal multi-step routing, single-worker short-circuit, and `max_steps` exhaustion.

---

## 10. Practical Examples

### Example A: Deterministic Offline Supervisor (Full Script)

See [code/01_supervisor_pattern.py](./code/01_supervisor_pattern.py) for the complete zero-API-key implementation with `researcher`, `analyst`, `writer`, and `synthesizer` nodes, step guards, error handling, and `assert` checks.

### Example B: LLM-Powered Subagent-as-Tool Supervisor (`langchain >= 1.0.0`)

```python
from langchain.agents import create_agent
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI

# Assumes research_graph and math_graph are compiled LangGraph subgraphs.
@tool
def delegate_research(question: str) -> str:
    """Delegate factual research and source gathering to the research specialist."""
    result = research_graph.invoke({"messages": [{"role": "user", "content": question}]})
    return str(result["messages"][-1].content)

@tool
def delegate_analysis(expression_and_context: str) -> str:
    """Delegate quantitative calculations and comparisons to the analyst specialist."""
    result = math_graph.invoke(
        {"messages": [{"role": "user", "content": expression_and_context}]}
    )
    return str(result["messages"][-1].content)

supervisor = create_agent(
    model=ChatOpenAI(model="gpt-4o-mini"),
    tools=[delegate_research, delegate_analysis],
    system_prompt=(
        "You are a team supervisor. Break the user request into subtasks, call "
        "specialist tools as needed, and synthesize a concise final answer."
    ),
)
```

---

## 11. Expected Output

Running `python 10-multi-agent-systems/02-supervisor-pattern/code/01_supervisor_pattern.py` with `langgraph >= 1.0.0` installed produces output similar to the following *(illustrative — `langgraph` is not preinstalled in this audit environment)*:

```text
=== Supervisor Pattern Demo (Offline) ===
Route log: supervisor->researcher -> researcher:ok -> supervisor->analyst -> analyst:ok -> supervisor->writer -> writer:ok -> supervisor:complete->synthesizer -> synthesizer:done
Steps taken: 3
Workers completed: ['researcher', 'analyst', 'writer']

Final Synthesized Answer:
Executive Brief for: Q3 cloud cost optimization plan
- [researcher] Identified 3 idle GPU clusters costing $18k/month.
- [analyst] Projected annual savings: $216k (32% compute reduction).
- [writer] Drafted 3-paragraph rollout memo with risk checklist.

Capped-Run Status: max_steps reached -> partial synthesis (1/3 workers)

All assertions passed.
```

---

## 12. Real-World Applications

- **Enterprise Research Assistant:** Supervisor coordinates web search, internal RAG, and citation verifier before drafting a report.
- **Customer Operations Desk:** Supervisor sequences account lookup, eligibility check, refund policy agent, and ticket composer.
- **Software Delivery Pipeline:** Engineering supervisor delegates to spec analyst, code generator, unit-test runner, and security reviewer.
- **Financial Due Diligence:** Supervisor dispatches filing extraction, ratio calculation, and red-flag compliance review.

---

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Clear central control, observability, and audit trail | Supervisor becomes a **single point of latency and bottleneck** |
| Strong context isolation when workers return compact summaries | Every worker bounce adds an extra supervisor LLM call (token cost) |
| Easy to insert HITL approvals, auth checks, and budgets in one node | Poor fit when **many** specialists interact directly with the user over multi-turn chat |
| Simple to debug, visualize, and extend with new workers | Overlapping worker descriptions cause misrouting / thrashing |

---

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| **No `max_steps` guard** | Infinite `supervisor -> researcher -> supervisor` loop ending in `GraphRecursionError` | Track `step_count` in state and force `goto="synthesizer"` at `max_steps`. |
| **Same-worker repeat loops** | Supervisor keeps re-invoking the same worker expecting different output | Track `completed_workers` or per-worker retry counts; surface failure reasons explicitly. |
| **Dumping full message histories** | Token bloat and supervisor confusion from raw tool outputs | Return distilled `WorkerResult` summaries or use subagent-as-tool wrappers. |
| **Vague worker tool descriptions** | Supervisor chooses wrong worker unpredictably | Write crisp *when to use / when NOT to use* descriptions for every worker. |
| **Mixing routing and prose in one prompt** | Unreliable structured output parsing or robotic user replies | Split `supervisor` (structured router) from `synthesizer` (final response writer). |
| **Missing return type annotation on `Command` node** | Mermaid diagram drops edges from supervisor | Always annotate `-> Command[Literal["worker_a", "worker_b", "synthesizer"]]`. |

---

## 15. Best Practices

1. **Prefer deterministic routing first** — if a subtask always needs `researcher` then `analyst`, encode that in Python rules and save LLM calls for genuine ambiguity.
2. **Isolate worker state** — give workers either compiled subgraphs with private schemas or `@tool` wrappers that return only the final summary.
3. **Require explicit completion metadata** — `status: Literal["ok", "error"]` lets the supervisor distinguish *done* from *failed*.
4. **Separate routing from synthesis** — keep supervisor output small (JSON decision) and let `synthesizer` produce user-facing text.
5. **Pair `max_steps` with `recursion_limit`** — set `recursion_limit >= 2 * max_steps + 4` so your graceful state guard triggers before a hard crash.
6. **Cap team size** — keep a single supervisor managing **3–6 workers**; beyond that, move to **Hierarchical Teams** (`03-hierarchical-agents`).

---

## 16. Comparison with Related Concepts

| Pattern | Control Ownership | Direct User Chat by Workers | Best Team Size | Token Overhead |
| :--- | :--- | :---: | :---: | :---: |
| **Supervisor** | Central coordinator | No (hub-and-spoke) | 2–6 workers | Medium (2 hops per task) |
| **Hierarchical Teams** | Multi-level supervisors | No | 6–25+ workers | Medium–High |
| **Network / Handoffs** | Peer agents | Yes (active agent owns turn) | 2–5 peers | Low–Medium (1 hop) |
| **Parallel Fan-Out (`Send`)** | Static/dynamic dispatcher | No | 2–20 independent tasks | Lowest latency |

---

## 17. Key Takeaways

- The **Supervisor Pattern** trades an extra routing hop for **centralized control, clean context isolation, and auditability**.
- In LangGraph `>= 1.0.0`, build it with **`StateGraph` + `Command[Literal[...]]`** (explicit graph router) or **`create_agent` + `@tool` subagent wrappers** (tool-calling supervisor).
- Always enforce **`max_steps`**, **per-worker retry limits**, **typed completion signals**, and **separate synthesis**.
- When a single supervisor accumulates >6–8 workers or deeply nested SOPs, promote groups of workers into **Hierarchical Subgraphs**.

---

## 18. Interview Questions & Answers

1. **Q: When would you choose a Router/Command Supervisor over a Subagent-as-Tool Supervisor?**  
   **A:** Choose `StateGraph` + `Command` when you need deterministic guardrails, strict state-machine auditability, custom per-step retries, explicit graph visualization, or predictable routing rules alongside an LLM. Choose `create_agent` + `@tool` wrappers when the supervisor must naturally converse with the user, call multiple specialists in parallel via standard tool calling, and benefit from concise tool-based encapsulation.

2. **Q: How do you prevent a supervisor from getting stuck re-calling the same failing worker?**  
   **A:** Return explicit structured status (`ok` / `error` + `error_reason`), maintain `completed_workers` and `worker_attempts` counters in state, enforce a hard `max_steps` ceiling, and route to a `synthesizer` or human escalation (`interrupt()`) once retries are exhausted.

3. **Q: Why is dumping raw worker transcripts back into the supervisor state an anti-pattern?**  
   **A:** Raw search scrapes, SQL results, and tool JSON rapidly pollute the supervisor's context window (*context rot*), inflate token bills on every subsequent turn, and degrade routing accuracy. Returning compact, typed summaries keeps supervisor context sharp and cheap.

4. **Q: How does `Command[Literal["a", "b", "synthesizer"]]` improve reliability in LangGraph?**  
   **A:** It makes routing and state updates **atomic** in one return value, validates destination targets explicitly, and exposes the possible outgoing edges to LangGraph's graph introspection and Mermaid visualization.

5. **Q: What happens when you scale a flat supervisor from 4 workers to 18 workers?**  
   **A:** Prompt size grows, tool/worker descriptions overlap, routing accuracy drops, and the supervisor prompt becomes hard to maintain. The fix is **Hierarchical Agent Teams**: group related workers under domain mid-level supervisors (e.g., Research Team, Engineering Team, Legal Team) behind a top-level supervisor.

6. **Q: Should the supervisor also write the final user-facing response?**  
   **A:** Usually no. Separating a lightweight structured-output **supervisor** (deciding *who runs next*) from a dedicated **synthesizer** node (assembling prose from `worker_results`) improves routing determinism, lowers latency/cost, and avoids leaking internal routing tags into final output.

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
