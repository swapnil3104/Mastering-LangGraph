# 🏛️ Hierarchical Agents in LangGraph

> **Module:** `10 — Multi-Agent Systems` | **Lesson:** `03 — Hierarchical Agents`  
> **Runtime Target:** `langgraph >= 1.0.0`, `langchain >= 1.0.0`, `python >= 3.11`  
> **Repository Path:** `10-multi-agent-systems/03-hierarchical-agents/notes.md`

---

## 1. Introduction

A single flat supervisor works well when coordinating 3–6 specialist workers. Once an organization grows to 10–30 capabilities — web research, internal RAG, SQL analytics, document drafting, code execution, security review, legal compliance — stuffing every worker description into one top-level prompt causes **misrouting, prompt bloat, and brittle maintenance**.

**Hierarchical Agent Teams** solve this by organizing agents like a real company: a **top-level executive supervisor** delegates domain objectives to **mid-level team supervisors**, each implemented as an independently compiled **LangGraph subgraph** managing its own focused specialists.

---

## 2. What Are Hierarchical Agents?

**Hierarchical Agents** form a **tree-shaped multi-agent architecture** (2+ levels deep) in which:

- **Top-level Supervisor (Parent Graph):** Understands the user's overarching goal and dispatches domain-level work to team subgraphs.
- **Team Subgraphs (Mid-level Supervisors):** Each compiled `StateGraph` owns a private state schema, internal workers, retry policies, and team-level synthesis.
- **Leaf Specialist Workers:** Focused nodes or sub-subgraphs executing concrete actions inside their team.

LangGraph supports **two subgraph integration modes**:
1. **Shared-schema subgraph (`add_node("team", team_graph)`):** Parent and child share overlapping state keys directly.
2. **Transformed / isolated-schema subgraph (wrapper node):** A thin parent node maps a minimal input dict into `team_graph.invoke(...)` and projects only the distilled output back to parent state — strongly preferred for **context isolation**.

---

## 3. Why It Is Important

- **Bounded Cognitive Load per Supervisor:** Each supervisor reasons over only 2–5 direct reports rather than 20 flat workers.
- **True Context Encapsulation:** Private scratchpads, raw HTML, SQL rows, and intermediate drafts stay trapped inside the team subgraph and never pollute parent checkpoints.
- **Modular Team Ownership & Testing:** Research, Engineering, and Compliance squads can version, benchmark, and unit-test their subgraphs independently.
- **Composable Checkpointing & Namespaces:** LangGraph tracks nested subgraph checkpoints via parent-child namespaces automatically.
- **Reuse Across Parent Graphs:** The same compiled `research_team_graph` can be mounted inside a customer-support app, a report generator, and an internal copilot.

---

## 4. Core Concepts & Terminology

| Term | Meaning | LangGraph Primitive |
| :--- | :--- | :--- |
| **Parent Graph** | Top-level graph holding global goal, team dispatch, and final deliverable | Outer `StateGraph(ParentState)` |
| **Compiled Subgraph** | Self-contained `StateGraph` compiled and used as a node or called inside a wrapper | `team_graph = team_builder.compile()` |
| **State Mapping / Adapter** | Wrapper translating `ParentState → TeamState → ParentState` | Wrapper node invoking `team_graph.invoke(...)` |
| **Private Subgraph State** | Keys that exist only inside a team (e.g., `raw_snippets`, `draft_iterations`) | Separate `TeamState(TypedDict)` |
| **`Command.PARENT`** | Escape hatch allowing a subgraph node to update and route the **parent** graph directly | `Command(update=..., goto="...", graph=Command.PARENT)` |
| **Checkpointer Inheritance** | Subgraphs automatically inherit the parent checkpointer when compiled without one | `builder.compile()` (child), `parent.compile(checkpointer=...)` |
| **Escalation Path** | Mechanism by which a mid-level team signals blockage upward to the executive supervisor | Structured `status="escalated"` or `Command.PARENT` |

---

## 5. How It Works Internally

1. **Parent superstep calls team node:** Parent supervisor selects `"research_team"` or `"writing_team"`.
2. **State boundary translation:**
   - If using a **wrapper node**, the wrapper builds a fresh `TeamState` dict containing only what the team needs (e.g., `{"objective": state["active_objective"]}`).
   - If using a **direct subgraph node**, LangGraph copies matching input keys into the child graph automatically.
3. **Subgraph internal supersteps:** The team runs its own supervisor ↔ workers loop inside an isolated namespace. Checkpoints (if enabled on the parent) are persisted under a child namespace.
4. **Return or parent jump:**
   - On normal completion, the subgraph outputs its final state, and the wrapper extracts only `{"team_summaries": [...], "completed_teams": [...]}` back into `ParentState`.
   - When a subgraph needs to jump straight to a sibling team or parent escalation node, a node inside the subgraph returns `Command(update=..., goto="parent_node", graph=Command.PARENT)`. Note that when using `Command.PARENT` from a direct subgraph, any keys in `update` must exist in the parent schema (and any list fields with reducers in the parent will reduce properly).
5. **Top-level termination:** Once all required teams report back (or `max_rounds` is hit), the top-level supervisor routes to the final `executive_summary` node → `END`.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TB
    START((START)) --> TOP["Top-Level Supervisor\n(Parent Graph)"]

    subgraph RT["Research Team Subgraph (Private State)"]
        direction TB
        RS["Research Lead"] --> WEB["Web Researcher"]
        RS --> DOC["Internal Docs Worker"]
        WEB --> RS
        DOC --> RS
        RS --> RSYN["Research Summary"]
    end

    subgraph ET["Delivery Team Subgraph (Private State)"]
        direction TB
        ES["Delivery Lead"] --> DR["Drafter"]
        ES --> RV["Reviewer"]
        DR --> ES
        RV --> ES
        ES --> ESYN["Delivery Summary"]
    end

    TOP -->|"Mapped Objective"| RT
    RT -->|"Distilled Report Only"| TOP
    TOP -->|"Mapped Objective"| ET
    ET -->|"Distilled Memo Only"| TOP
    TOP --> FIN["Executive Synthesizer"]
    FIN --> END((END))
```

---

## 7. Important APIs, Classes, Methods & Parameters

| API / Pattern | Details & Behavior |
| :--- | :--- |
| `parent.add_node("research_team", research_subgraph)` | Direct subgraph node when parent and child share schema keys. |
| `def call_team(state): res = team_subgraph.invoke(inp); return out` | Wrapper node providing **strict schema isolation** and explicit error handling. |
| `Command(update={...}, goto="target", graph=Command.PARENT)` | Routes directly from inside a subgraph to a node in the enclosing parent graph. |
| `parent_graph.stream(inp, subgraphs=True)` | Streams events from both parent and nested subgraphs with namespace tuples. |
| `parent_builder.compile(checkpointer=InMemorySaver())` | Enables persistence across both parent and child graphs (leave child `compile()` without its own checkpointer unless you need independent memory). |
| `child_builder.compile(checkpointer=True)` | Explicitly enables isolated per-subgraph checkpoint history for multi-turn team conversations. |
| `from langchain.agents import create_agent` | Modern (`>= 1.0.0`) way to construct leaf LLM workers or team leads inside subgraphs (replaces `langgraph.prebuilt.create_react_agent`). |

---

## 8. Syntax & Code Explanations

### 8.1 Isolated Schema Wrapper (Recommended for Production)

```python
class ParentState(TypedDict):
    goal: str
    completed_teams: Annotated[list[str], operator.add]
    team_outputs: Annotated[list[dict[str, str]], operator.add]
    final_report: str

class ResearchTeamState(TypedDict):
    objective: str
    raw_hits: list[str]      # Private! Never leaks to ParentState.
    team_summary: str

def run_research_team(state: ParentState) -> dict[str, object]:
    team_result = research_subgraph.invoke({
        "objective": state["goal"],
        "raw_hits": [],
        "team_summary": "",
    })
    return {
        "completed_teams": ["research"],
        "team_outputs": [{"team": "research", "summary": team_result["team_summary"]}],
    }
```

### 8.2 Jumping Upward with `Command.PARENT`

```python
from langgraph.types import Command

def team_blocker_node(state: ResearchTeamState) -> Command:
    # Only valid when this subgraph is added directly as a node in the parent graph.
    return Command(
        update={"escalation_reason": "Missing compliance clearance"},
        goto="compliance_review",
        graph=Command.PARENT,
    )
```

> **Important Nuance:** `Command.PARENT` works cleanly when a subgraph is mounted as a direct node via `parent.add_node("team", subgraph)`. When calling `subgraph.invoke(...)` inside a plain Python wrapper function, return a structured escalation field (e.g., `status="escalated"`) and let the wrapper return `Command(goto=..., update=...)` in the parent graph.

---

## 9. Step-by-Step Implementation

1. **Map domains to teams** — cluster 2–5 cohesive workers per team subgraph (e.g., *Research*, *Engineering*, *Review*).
2. **Define private `TeamState` schemas** — keep raw scrapes, tool outputs, and internal loop counters strictly inside each team.
3. **Build & unit-test each subgraph standalone** — invoke `team_graph.invoke(...)` with synthetic fixtures before touching the parent.
4. **Define `ParentState`** — include only cross-team objectives, distilled summaries, team completion flags, and top-level step caps.
5. **Wrap subgraphs in state-mapping adapter nodes** (or share minimal keys + use `Command.PARENT` when direct parent jumping is needed).
6. **Wire top-level supervisor** — delegate across teams with a `max_rounds` guard and a final `executive_synthesizer` node.
7. **Stream with `subgraphs=True`** during debugging to inspect nested execution traces cleanly.

---

## 10. Practical Examples

See [code/01_hierarchical_agents.py](./code/01_hierarchical_agents.py) for a complete runnable offline implementation containing:
- **Subgraph 1 (`research_team`):** `research_lead` coordinating `web_scout` and `docs_scout` with private `raw_hits` that never leak upward.
- **Subgraph 2 (`delivery_team`):** `delivery_lead` coordinating `drafter` and `qa_reviewer` with private `draft_versions`.
- **Parent Graph:** `exec_supervisor` dispatching teams sequentially via isolated state-mapping adapters, enforcing `max_rounds`, and producing the final report.
- **Direct Subgraph + `Command.PARENT` Example:** Minimal helper demonstrating upward parent routing cleanly.

---

## 11. Expected Output

Running `python 10-multi-agent-systems/03-hierarchical-agents/code/01_hierarchical_agents.py` with `langgraph >= 1.0.0` installed produces output similar to the following *(illustrative — `langgraph` is not preinstalled in this audit environment)*:

```text
=== Hierarchical Agents Demo (Offline) ===
Parent trace: exec->research -> exec->delivery -> exec:synthesize -> exec:done
Completed teams: ['research', 'delivery']
Private keys leaked to parent? False

Executive Deliverable:
Goal: Launch Enterprise SSO Feature
[research] Verified OIDC/SAML2 requirements and 2 enterprise customer blockers.
[delivery] Produced launch checklist and passed internal QA rubric (rev 2).

All assertions passed.
```

---

## 12. Real-World Applications

- **Autonomous Software Organization:** CTO supervisor over Product Team (PM + Spec Writer), Engineering Team (Coder + Test Runner), and Security Team (SAST + Reviewer).
- **Enterprise Market Intelligence:** VP Research supervisor coordinating Financial Filings Team, News/Web Team, and Executive Brief Team.
- **Multi-Brand Customer Support:** Global router over Tier-1 Support Team, Billing/Refunds Team, and Technical Escalation Team.
- **Legal & Compliance Review:** General Counsel supervisor over Contract Extraction Team, Policy Matching Team, and Redline Drafting Team.

---

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Scales cleanly to **10–30+ specialists** without prompt bloat | Extra abstraction layers increase **latency** (multiple supervisor hops) |
| Strict **context isolation** via private subgraph state schemas | Harder to trace cross-level bugs without `stream(subgraphs=True)` / tracing |
| Teams can be built, tested, and deployed independently | Overkill for simple 2–3 agent workflows (use a flat supervisor instead) |
| Clear escalation paths and organizational alignment | Poor boundary design causes duplicate work between sibling teams |

---

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| **Passing entire `ParentState` into every subgraph** | Raw context bloats across every team level | Use explicit wrapper nodes mapping minimal inputs and distilled outputs. |
| **Calling `Command.PARENT` from inside `subgraph.invoke()` wrapper** | Unexpected error or ignored parent jump | Use `Command.PARENT` only in direct subgraph nodes (`add_node("t", subgraph)`); otherwise return a status flag to the wrapper. |
| **Attaching separate `InMemorySaver()` to child without intending isolation** | Parent time-travel / resume does not match child state | Omit `checkpointer` on child `compile()` to inherit the parent's checkpointer. |
| **Deep nesting (4–5+ levels)** | Exponential latency and debugging nightmares | Keep hierarchies **2–3 levels max** (Parent → Team → Worker). |
| **Missing `subgraphs=True` when streaming** | Parent looks "stuck" while a team subgraph works | Pass `subgraphs=True` to `.stream()` to surface child events. |

---

## 15. Best Practices

1. **Enforce a 2–3 level cap** — flatten deeper hierarchies unless distinct domain ownership demands another layer.
2. **Default to wrapper-node isolation** — explicit input/output mapping prevents accidental state-key collisions.
3. **Name nodes with team prefixes** (`research_lead`, `research_web`) so traces stay readable.
4. **Unit-test subgraphs standalone** before integrating them into the parent graph.
5. **Pass a `recursion_limit` covering nested hops** — budget for `parent_hops × team_hops`.
6. **Return structured `status` + `summary` + `blockers`** from every team so the parent can re-plan intelligently.

---

## 16. Comparison with Related Concepts

| Pattern | Hierarchy Depth | State Isolation | Best Fit |
| :--- | :---: | :---: | :--- |
| **Flat Supervisor** | 1 level | Good | 2–6 specialists in one domain |
| **Hierarchical Teams** | 2–3 levels | Excellent (per-team private schemas) | 6–30 specialists across distinct domains |
| **Network of Agents** | Flat (peer mesh) | Moderate | Fluid peer-to-peer turn taking |
| **Subagent-as-Tool** | 1–2 levels | Excellent | Conversational supervisor invoking focused helpers |

---

## 17. Key Takeaways

- Graduate from a flat Supervisor to **Hierarchical Teams** when worker count, prompt size, or team ownership outgrows one coordinator.
- LangGraph **compiled subgraphs** let every team encapsulate its own state schema, loops, and retry logic.
- Prefer **wrapper adapter nodes** for strict state isolation; reserve `Command.PARENT` for direct subgraph nodes that truly need to jump into parent control flow.
- Keep nesting shallow (**2–3 levels**) and debug with `stream(..., subgraphs=True)`.

---

## 18. Interview Questions & Answers

1. **Q: When should you choose Hierarchical Agents over a flat Supervisor?**  
   **A:** Move to Hierarchical Agents when a single supervisor manages more than ~6–8 workers, when worker tool descriptions start overlapping and causing misrouting, when different teams require isolated private state schemas, or when separate engineering teams own different agent capabilities.

2. **Q: How do wrapper-node subgraphs compare to directly adding a compiled subgraph via `add_node`?**  
   **A:** Direct `add_node("team", team_graph)` shares overlapping schema keys automatically and supports `Command(graph=Command.PARENT)` jumps. Wrapper nodes invoke `team_graph.invoke(mapped_input)` manually, giving complete schema isolation, custom error handling, and protection against accidental key collisions.

3. **Q: How does checkpointing behave in LangGraph subgraphs?**  
   **A:** When a subgraph is compiled *without* a checkpointer and mounted inside a parent graph compiled *with* a checkpointer, LangGraph automatically propagates checkpointing into the subgraph under a nested namespace. Passing `checkpointer=True` gives the subgraph its own independent multi-turn memory; `checkpointer=False` disables checkpointing inside it.

4. **Q: What is `Command.PARENT`, and what common mistake do developers make with it?**  
   **A:** `Command(update=..., goto="node", graph=Command.PARENT)` lets a node inside a subgraph update the parent graph's state and route directly to a sibling/parent node. A common mistake is returning `Command.PARENT` from inside a subgraph called manually via `.invoke()` inside a wrapper function — or returning state keys that lack proper reducers in the parent schema when parallel updates occur.

5. **Q: How do you prevent a failure inside a child team from crashing the entire parent workflow?**  
   **A:** Catch expected errors inside the team subgraph or wrapper adapter, enforce internal step/retry caps, and return a typed outcome (`status="error"`, `blocker="..."`, `partial_summary="..."`) so the parent supervisor can retry, reroute to a fallback team, or escalate cleanly via `interrupt()`.

6. **Q: How do you debug latency bottlenecks inside a 3-level hierarchical graph?**  
   **A:** Use `graph.stream(input_state, subgraphs=True)` (or LangSmith tracing) to inspect namespace-tagged superstep durations per team, verify whether mid-level supervisors make unnecessary hops, and replace deterministic team sequences with static edges.

---

## 19. Official Documentation & References

- [LangGraph Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs)
- [LangGraph Graph API (`Command.PARENT`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain Multi-Agent Overview](https://docs.langchain.com/oss/python/langchain/multi-agent)
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
