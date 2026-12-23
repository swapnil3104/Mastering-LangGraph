# 🤝 Multi-Agent Fundamentals in LangGraph

> **Module:** `10 — Multi-Agent Systems` | **Lesson:** `01 — Multi-Agent Fundamentals`  
> **Runtime Target:** `langgraph >= 1.0.0`, `langchain >= 1.0.0`, `python >= 3.11`  
> **Repository Path:** `10-multi-agent-systems/01-multi-agent-fundamentals/notes.md`

Multi-agent systems (MAS) extend single-agent LLM loops into **coordinated teams of specialized agents** modeled as stateful graphs. Instead of forcing one giant prompt and dozens of tools into a single context window, LangGraph lets you decompose complex workflows across focused nodes and subgraphs with **explicit state contracts, deterministic control flow, durable checkpointing, and human-in-the-loop (HITL) safety**.

---

## 📑 Table of Contents

1. [🌟 Fundamentals: What Is a Multi-Agent System?](#1--fundamentals-what-is-a-multi-agent-system)
2. [🧠 Core Concepts & Terminology](#2--core-concepts--terminology)
3. [⚖️ Single-Agent vs. Multi-Agent Architecture](#3--single-agent-vs-multi-agent-architecture)
4. [🏗️ Core Multi-Agent Architectural Patterns](#4--core-multi-agent-architectural-patterns)
5. [🔌 State Management, Communication & Context Engineering](#5--state-management-communication--context-engineering)
6. [💻 Practical LangGraph Code Examples](#6--practical-langgraph-code-examples)
7. [🌍 Real-World Use Cases & Examples](#7--real-world-use-cases--examples)
8. [✅ Advantages & ⚠️ Limitations](#8--advantages--️-limitations)
9. [🚀 Advanced Concepts](#9--advanced-concepts)
10. [🛡️ Best Practices & Common Mistakes](#10-️-best-practices--common-mistakes)
11. [🎯 Interview Preparation Points](#11--interview-preparation-points)
12. [🧪 Practical Mini-Project: Technical Research & QA Team](#12--practical-mini-project-technical-research--qa-team)
13. [⚡ Quick Revision & Visual Roadmap](#13--quick-revision--visual-roadmap)
14. [📚 Official Documentation & References](#14--official-documentation--references)

---

## 1. 🌟 Fundamentals: What Is a Multi-Agent System?

### 1.1 Definition

A **Multi-Agent System (MAS)** in LangGraph is a graph-based software architecture in which **two or more autonomous or semi-autonomous LLM-powered actors (agents)** collaborate, delegate, critique, or run in parallel to achieve a shared objective.

In LangGraph, **every agent is simply a node or a compiled subgraph** inside a `StateGraph` orchestrated by a Pregel-inspired Bulk Synchronous Parallel (BSP) runtime.

```mermaid
flowchart LR
    U["User Input"] --> G["LangGraph StateGraph Runtime"]
    subgraph G["Multi-Agent Graph (Shared / Scoped State)"]
        direction LR
        A1["Agent A\n(Researcher)"] <--> S[("Typed State\n+ Reducers")]
        A2["Agent B\n(Writer)"] <--> S
        A3["Agent C\n(Reviewer)"] <--> S
    end
    G --> OUT["Final Output"]
```

### 1.2 Why Move Beyond a Single Agent?

A single ReAct agent works brilliantly when it has a narrow domain, a small toolset (typically 3–8 tools), and short conversations. It begins to degrade when **complexity crosses three thresholds**:

| Scaling Bottleneck | What Fails in a Single Agent | How Multi-Agent Solves It |
| :--- | :--- | :--- |
| **Tool Overload** | Passing 25–100+ tool schemas confuses tool selection and burns prompt tokens | Each specialist agent sees only its domain-specific tools |
| **Context Window Pollution** | Raw web scrapes, SQL dumps, and long scratchpads degrade reasoning (*context rot*) | Intermediate work stays isolated inside each subagent's private state |
| **Conflicting Instructions** | One system prompt tries to enforce research, coding, legal, and tone rules simultaneously | Separate prompts give each agent one clear role and rubric |
| **Lack of Specialization** | Same expensive model handles trivial routing and deep reasoning | Route cheap tasks to small models and hard tasks to frontier models |
| **Team & Code Modularity** | Monolithic prompt changes break unrelated behaviors | Teams own, test, and version individual subgraphs independently |

### 1.3 Fundamental Building Blocks

Every LangGraph multi-agent system rests on **four pillars**:

1. **Roles (Specialization):** Distinct system prompts, toolsets, structured output schemas, and model choices per agent.
2. **State (Memory Contract):** Strongly typed state schemas (`TypedDict`, `dataclass`, or Pydantic `BaseModel`) with pure **reducers** governing concurrent merges.
3. **Topology (Control Flow):** Directed edges, conditional edges, dynamic routing (`Command`), fan-out (`Send`), and cycles connecting agents.
4. **Protocol (Communication):** Explicit rules for what information crosses agent boundaries — full message history, summarized handoff artifacts, or structured JSON payloads.

### 1.4 The Workflows vs. Agents Spectrum

LangGraph encourages placing every step as far toward **deterministic** as the task allows, using LLM autonomy only where ambiguity genuinely requires it.

```mermaid
flowchart LR
    P["Prompt Chaining\n(Deterministic Steps)"] --> R["Routing\n(Single Branch)"]
    R --> PAR["Parallelization\n(Fan-Out / Fan-In)"]
    PAR --> OW["Orchestrator-Workers\n(Dynamic Planning)"]
    OW --> EV["Evaluator-Optimizer\n(Bounded Critique Loop)"]
    EV --> MA["Autonomous Multi-Agent\n(Dynamic Handoffs / Teams)"]
```

| Level | Control Flow Owned By | Predictability | Latency & Cost | Ideal Fit |
| :--- | :--- | :---: | :---: | :--- |
| **Workflow (Chaining/Routing)** | Your Python code | Very High | Lowest | ETL, fixed pipelines, known SOPs |
| **Single Agent** | One LLM tool-calling loop | Medium | Low–Medium | Focused Q&A, 3–8 tools, short tasks |
| **Structured Multi-Agent** | Hybrid (code + supervisor LLM) | Medium–High | Medium | Enterprise research, coding + QA, support triage |
| **Decentralized Multi-Agent** | Peer LLMs via handoffs | Lower | High | Open-ended negotiation, dynamic exploration |

---

## 2. 🧠 Core Concepts & Terminology

Understanding exact terminology prevents architectural confusion across documentation, codebases, and interviews.

### 2.1 Multi-Agent Glossary Table

| Term | Definition | LangGraph Representation |
| :--- | :--- | :--- |
| **Agent** | An LLM running in a loop with tools and a system prompt to accomplish a goal | Node callable or compiled subgraph (e.g., `create_agent`) |
| **Subagent** | A specialist agent invoked as a subtask by a main/supervisor agent | Compiled subgraph called inside a node or wrapped as a `@tool` |
| **Supervisor** | A central coordinator agent that decides *which* specialist runs next and synthesizes results | Routing node returning `Command(goto=...)` or conditional edges |
| **Router** | A lightweight classifier (LLM or rule-based) that dispatches an input to one or more verticals | Conditional edge function or `Send` fan-out node |
| **Handoff** | Explicit transfer of active execution control and context from one agent to another | `Command(update={...}, goto="next_agent")` |
| **Swarm** | Decentralized peer-to-peer agents where specialists directly hand off to one another | Cyclic graph of peer nodes using `Command` + `active_agent` state |
| **Hierarchical Team** | Multi-level tree where a top supervisor delegates to sub-supervisors managing their own worker teams | Nested compiled subgraphs using `Command.PARENT` when escalating |
| **Subgraph** | A complete `CompiledStateGraph` embedded as a node inside a parent graph | `parent.add_node("team", compiled_subgraph)` or wrapper node |
| **Shared State** | Keys visible to and updated by multiple agents across the same graph | Parent `StateGraph` `TypedDict` schema with reducers |
| **Private State** | Scratchpad/intermediate keys visible only inside one agent or subgraph | Distinct `input_schema`, `output_schema`, or subgraph-only keys |
| **Context Isolation** | Preventing raw intermediate tool noise from leaking into other agents' prompts | Filtering `messages` or mapping only summary artifacts out of a subgraph |
| **Super-step** | One synchronous execution round in the Pregel runtime where active nodes run and merge updates | Internal runtime tick; increments toward `recursion_limit` |
| **Reducer** | Pure merge function attached via `Annotated[T, fn]` controlling concurrent writes to a state key | `operator.add`, `add_messages`, or custom dedup/merge function |
| **`Command`** | Return primitive combining a state `update` with a dynamic `goto` target (and optional `graph`) | `Command(update={...}, goto="target", graph=Command.PARENT)` |
| **`Send`** | Dynamic fan-out primitive spawning parallel node invocations with custom per-worker payloads | `[Send("worker", {"item": x}) for x in items]` |
| **Checkpointer** | Persistence backend saving state snapshots after every super-step for resume & time travel | `InMemorySaver`, `SqliteSaver`, `PostgresSaver` |
| **Store** | Cross-thread long-term memory abstraction separate from single-run checkpoints | `InMemoryStore`, `PostgresStore` |
| **Recursion Limit** | Upper bound on super-steps executed in one run before raising `GraphRecursionError` | `config={"recursion_limit": 25}` (default `25`) |
| **Ping-Pong Loop** | Pathological cycle where Agent A and Agent B repeatedly hand off without progressing | Prevented by `iteration` counters, structured exit conditions, and `recursion_limit` |

### 2.2 `Command` vs. `Send` vs. Conditional Edges

| Mechanism | Primary Use | Updates State? | Parallel Fan-Out? | Crosses Subgraph Boundary? |
| :--- | :--- | :---: | :---: | :---: |
| **`add_conditional_edges`** | Pure routing based on already-written state | No | Yes (return `list[str]`) | No |
| **`Command`** | Dynamic handoff combining state update + next node | **Yes** | Yes (in list scenarios) | **Yes** (`graph=Command.PARENT`) |
| **`Send`** | Map-reduce dynamic fan-out with per-worker payloads | Per-worker input only | **Yes** (dynamic N) | No |

### 2.3 Two Ways to Invoke Agents Inside Multi-Agent Systems

| Pattern | How the Agent Is Wrapped | Key Benefit | Key Trade-off |
| :--- | :--- | :--- | :--- |
| **Agents as Tools (Subagents Pattern)** | Main supervisor exposes `research_tool`, `code_tool`; each tool invokes a subagent and returns a string/summary | Strongest context isolation; supervisor retains full control of the user conversation | Extra LLM hop through supervisor on every turn; harder for subagent to speak directly to user |
| **Agents as Graph Nodes (Handoff Pattern)** | Each agent is a graph node (or subgraph) transitioning via `Command(goto=...)` | Subagent can converse directly with the user, stream tokens natively, and persist active turn | Requires explicit handoff rules to avoid drift or ping-pong loops |

---

## 3. ⚖️ Single-Agent vs. Multi-Agent Architecture

Choosing multi-agent is an **engineering trade-off**, not a default badge of sophistication.

| Dimension | Single-Agent Architecture | Multi-Agent Architecture |
| :--- | :--- | :--- |
| **System Prompt Complexity** | High (one monolithic prompt) | Low per agent (focused role prompts) |
| **Tools per LLM Call** | All tools loaded simultaneously | Only relevant subset per specialist |
| **Context Efficiency** | Degrades as unrelated tool traces pile up | High via context isolation & summarization |
| **Latency** | Lower (fewer sequential LLM hops) | Higher sequentially; lower when parallelized via `Send` |
| **Token Cost** | Lower for small tasks | Higher coordination overhead unless small models handle routing/workers |
| **Debugging & Tracing** | Simple linear trace | Branching/nested traces (requires LangSmith or structured logs) |
| **Fault Tolerance** | Single failure aborts the loop | Isolated subgraph retries, fallbacks, and partial recovery |
| **Parallelism** | Only parallel tool calls within one turn | Full parallel specialist execution across branches |
| **Independent Testing** | Harder to isolate sub-skills | Each subgraph unit-tested independently |
| **Recommended Starting Point** | **Always start here first** | Introduce when single agent hits measurable quality/context/tool limits |

### 3.1 Decision Flowchart: Should You Use Multi-Agent?

```mermaid
flowchart TD
    Q1{"Can deterministic code\nsolve the workflow?"} -->|Yes| WF["Use Plain Workflow Graph\n(No Autonomous Agent Needed)"]
    Q1 -->|No| Q2{"Fewer than 8-10 tools\nand single clear persona?"}
    Q2 -->|Yes| Q3{"Does context bloat or\nconflicting instructions hurt evals?"}
    Q3 -->|No| SA["Use Single Agent\n(Simpler, Cheaper, Faster)"]
    Q3 -->|Yes| MA["Introduce Multi-Agent\nSplit Into Specialists"]
    Q2 -->|No| Q4{"Can subtasks execute\nindependently in parallel?"}
    Q4 -->|Yes| PAR["Use Router / Parallel Fan-Out\n(Send + Synthesizer)"]
    Q4 -->|No| Q5{"Need centralized planning\nor quality review?"}
    Q5 -->|Yes| SUP["Use Supervisor or\nHierarchical Team"]
    Q5 -->|No| HO["Use Handoff / Swarm\n(Command Routing)"]
```

---

## 4. 🏗️ Core Multi-Agent Architectural Patterns

Below are the **six foundational multi-agent topologies** you will encounter in LangGraph (explored individually in Lessons `02`–`10` of this module).

### 4.1 Supervisor Pattern (Centralized Orchestrator / Subagents)

A central **Supervisor** receives the request, delegates work to specialized worker agents, inspects their responses, and decides whether to delegate again or finalize the answer.

```mermaid
flowchart TB
    START((START)) --> SUP["Supervisor Agent"]
    SUP -->|"delegate research"| R["Research Agent"]
    SUP -->|"delegate analysis"| A["Analyst Agent"]
    SUP -->|"delegate drafting"| W["Writer Agent"]
    R --> SUP
    A --> SUP
    W --> SUP
    SUP -->|"finish"| END((END))
```

- **Strengths:** Easy to reason about, single audit/approval point, consistent final voice.
- **Weaknesses:** Supervisor can become a latency and token bottleneck (every step bounces through it).

### 4.2 Router Pattern (Classification & Parallel Dispatch)

A **Router** classifies the query once and routes it to one vertical specialist or fans out in parallel to several specialists before merging their outputs.

```mermaid
flowchart LR
    IN["User Query"] --> RT["Router / Classifier"]
    RT -->|"billing"| B["Billing Agent"]
    RT -->|"docs"| D["Docs RAG Agent"]
    RT -->|"account"| AC["Account Agent"]
    B --> SYN["Synthesizer"]
    D --> SYN
    AC --> SYN
    SYN --> OUT["Unified Response"]
```

- **Strengths:** Minimal hops, naturally parallelizable with `Send`, low latency.
- **Weaknesses:** Less suited for tasks requiring iterative back-and-forth planning.

### 4.3 Network / Handoffs Pattern (Decentralized / Swarm)

Specialist agents communicate **peer-to-peer**. Each agent has explicit handoff paths to transfer control directly to the right next specialist without returning to a central boss.

```mermaid
flowchart LR
    T["Triage Agent"] <-->|"handoff"| B["Billing Agent"]
    T <-->|"handoff"| TECH["Tech Support Agent"]
    B <-->|"handoff"| TECH
    B -->|"resolved"| END((END))
    TECH -->|"resolved"| END
```

- **Strengths:** Lower routing overhead for conversational turns; sticky active agent resumes directly on the next user turn.
- **Weaknesses:** Harder to visualize global control flow; higher risk of ping-pong loops without strict guardrails.

### 4.4 Hierarchical Agent Teams

When a flat supervisor would manage too many workers (typically > 7–10), group specialists into **teams**, each with its own team supervisor compiled as a **subgraph**.

```mermaid
flowchart TB
    TOP["Executive Supervisor"] --> RT["Research Team\n(Subgraph)"]
    TOP --> CT["Engineering Team\n(Subgraph)"]
    subgraph RT["Research Subgraph"]
        RS["Research Lead"] --> WEB["Web Searcher"]
        RS --> DOC["Paper Reader"]
    end
    subgraph CT["Engineering Subgraph"]
        CS["Tech Lead"] --> COD["Coder"]
        CS --> QA["Test Runner"]
    end
    TOP --> FIN["Final Deliverable"]
```

- **Strengths:** Scales cleanly to large organizations of agents; clean ownership boundaries across engineering squads.
- **Weaknesses:** Deep nesting multiplies latency, token consumption, and state-mapping complexity.

### 4.5 Evaluator-Optimizer (Critique / Debate Loop)

One or more generator agents propose solutions while an independent **Critic / QA Agent** scores them against explicit criteria and loops back until quality passes or the iteration budget runs out.

```mermaid
flowchart LR
    GEN["Generator Agent"] --> CRIT["Critic / QA Agent"]
    CRIT -->|"score < threshold\nand retry < max"| GEN
    CRIT -->|"approved OR\nretry == max"| OUT["Final Output"]
```

- **Strengths:** Dramatically improves factual accuracy, code correctness, and formatting compliance.
- **Weaknesses:** Unbounded loops can blow up cost; always enforce `max_retries`.

### 4.6 Pattern Comparison Matrix

| Pattern | Topology | Control Owner | Latency | Loop Risk | Best For |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **Supervisor / Subagents** | Star (hub-and-spoke) | Central LLM | Medium | Low–Medium | Multi-step research, planning, unified final response |
| **Router / Parallel** | Tree / DAG | Classifier / code | **Lowest** | None | Multi-source search, intent triage, map-reduce |
| **Network / Handoffs (Swarm)** | Mesh / peer graph | Active peer agent | Low–Medium | **High** | Customer support, multi-turn specialist conversations |
| **Hierarchical Teams** | Tree of star subgraphs | Tiered supervisors | High | Medium | Complex enterprise pipelines (10+ specialists) |
| **Evaluator-Optimizer** | Bounded cycle | Critic / Rubric | Medium–High | Medium (guarded) | Code review, compliance checks, report QA |

---

## 5. 🔌 State Management, Communication & Context Engineering

In LangGraph, **agents do not talk over hidden sockets — they communicate strictly through typed state updates**. Designing that state contract is the single highest-leverage skill in multi-agent engineering.

### 5.1 Three Communication Models

| Model | What Agents Share | Token Footprint | Auditability | Best Use Case |
| :--- | :--- | :---: | :---: | :--- |
| **Full Shared Message History** | Entire `messages` list (including tool calls & outputs) | Highest (grows fast) | Full raw trace | Peer handoffs / Swarm where next agent needs exact prior dialogue |
| **Final-Message / Filtered View** | Only final `AIMessage` from each specialist (tool traces stripped) | Medium | Good | Supervisor workflows where internal tool noise hurts focus |
| **Structured Artifact State** | Typed fields like `research_notes: list[str]`, `draft: str`, `verdict: str` | **Lowest** | **Best** | Production pipelines requiring deterministic handoffs & validation |

### 5.2 Sequence Diagram: Isolated vs. Shared State Handoff

```mermaid
sequenceDiagram
    actor User
    participant Sup as Supervisor (Parent State)
    participant Res as Researcher (Subgraph)
    participant Wri as Writer (Node)

    User->>Sup: "Compare LangGraph vs DAGs"
    Sup->>Res: Invoke with task="Gather facts" (filtered input)
    Note over Res: Private tool calls & raw scrapes<br/>stay inside subgraph state
    Res-->>Sup: Return structured summary only<br/>(context isolation!)
    Sup->>Wri: Hand off summary + tone guidelines
    Wri-->>Sup: Return polished draft
    Sup-->>User: Final answer
```

### 5.3 Parent-Subgraph State Schema Strategies

LangGraph supports **two subgraph integration strategies**:

| Strategy | When to Use | Code Shape |
| :--- | :--- | :--- |
| **1. Shared Keys (Direct Node)** | Parent and subgraph share common state keys (e.g., `messages`) | `parent.add_node("sub", compiled_sub)` |
| **2. Disjoint Schemas (Wrapper Node)** | Subgraph has its own private/internal state keys | Wrap `compiled_sub.invoke(...)` inside a Python function transforming input/output |

### 5.4 Reducers & Concurrent Write Safety

When two parallel agents execute in the **same super-step** and write to the same key, LangGraph requires a **reducer**. Without one, the runtime immediately raises `InvalidUpdateError`.

```python
import operator
from typing import Annotated, TypedDict
from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


def merge_unique_sources(left: list[str], right: list[str]) -> list[str]:
    """Pure, deterministic reducer that appends while preserving order and deduplicating."""
    return list(dict.fromkeys([*left, *right]))


class TeamState(TypedDict):
    # Append-only ID-aware chat history (supports deduplication & RemoveMessage)
    messages: Annotated[list[AnyMessage], add_messages]
    # Parallel agents can safely append findings simultaneously
    findings: Annotated[list[str], operator.add]
    # Custom dedupe reducer for source URLs/IDs
    sources: Annotated[list[str], merge_unique_sources]
    # Last-write-wins scalar (only one node should write per super-step)
    active_agent: str
    iteration: int
```

### 5.5 Key Context Engineering Techniques

- **Tool Output Stripping:** Remove verbose `ToolMessage` payloads when transferring work from a Researcher to a Writer.
- **Input/Output Schema Projection:** Use `StateGraph(InternalState, input_schema=PublicInput, output_schema=PublicOutput)` so scratchpad keys never leak out.
- **Summarization Checkpoints:** Periodically compress old messages into a `summary: str` field using `RemoveMessage` + a running summary.
- **Explicit Ownership of Scalar Keys:** Only one node writes a non-reduced scalar key per super-step; parallel writers always use reducers.

---

## 6. 💻 Practical LangGraph Code Examples

> **Note:** The examples below use pure deterministic Python stubs where an LLM call would sit so you can run, test, and inspect graph topologies **immediately without API keys**. Replace the stub logic inside each node with `llm.invoke(...)` or `llm.with_structured_output(...).invoke(...)` in production.

### 6.1 Example 1: Dynamic Handoffs with `Command`

Demonstrates **peer-to-peer handoffs** using `Command(update=..., goto=...)` with explicit `Literal` return type annotations so LangGraph can statically validate and draw dynamic edges.

```python
from typing import Literal, TypedDict
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command


class SupportState(TypedDict):
    query: str
    active_agent: str
    hops: int
    resolution: str


def triage_agent(
    state: SupportState,
) -> Command[Literal["billing_agent", "tech_agent", "__end__"]]:
    """Routes incoming queries based on intent and tracks hop count."""
    query_lower = state["query"].lower()
    hops = state.get("hops", 0) + 1

    if "refund" in query_lower or "invoice" in query_lower:
        return Command(
            update={"active_agent": "billing_agent", "hops": hops},
            goto="billing_agent",
        )
    if "error" in query_lower or "timeout" in query_lower:
        return Command(
            update={"active_agent": "tech_agent", "hops": hops},
            goto="tech_agent",
        )
    return Command(
        update={
            "active_agent": "triage_agent",
            "hops": hops,
            "resolution": "Answered directly by Triage: please clarify your request.",
        },
        goto=END,
    )


def billing_agent(state: SupportState) -> Command[Literal["tech_agent", "__end__"]]:
    """Handles billing tickets and escalates technical root causes if needed."""
    hops = state.get("hops", 0) + 1
    if "timeout" in state["query"].lower() and hops < 4:
        return Command(
            update={"active_agent": "tech_agent", "hops": hops},
            goto="tech_agent",
        )
    return Command(
        update={
            "hops": hops,
            "resolution": f"Billing resolved: {state['query']}",
        },
        goto=END,
    )


def tech_agent(state: SupportState) -> Command[Literal["__end__"]]:
    """Handles technical troubleshooting and finishes the flow."""
    return Command(
        update={
            "hops": state.get("hops", 0) + 1,
            "resolution": f"Tech Support resolved: {state['query']}",
        },
        goto=END,
    )


builder = StateGraph(SupportState)
builder.add_node("triage_agent", triage_agent)
builder.add_node("billing_agent", billing_agent)
builder.add_node("tech_agent", tech_agent)
builder.add_edge(START, "triage_agent")

graph = builder.compile()
result = graph.invoke(
    {
        "query": "My invoice refund failed with a timeout error",
        "active_agent": "triage_agent",
        "hops": 0,
        "resolution": "",
    }
)
print(result)
```

**Why this matters:** `Command` merges state update and routing into **one atomic transition**. Notice the `hops < 4` guard — even in a simple handoff graph, bounding hops prevents infinite ping-pong loops.

---

### 6.2 Example 2: Parallel Specialist Fan-Out with `Send`

Demonstrates **dynamic map-reduce parallelism**: a dispatcher spawns N specialist workers concurrently in the same super-step, and a reducer safely aggregates their outputs.

```python
import operator
from typing import Annotated, TypedDict
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send


class ResearchState(TypedDict):
    question: str
    domains: list[str]
    reports: Annotated[list[str], operator.add]
    final_answer: str


class WorkerInput(TypedDict):
    domain: str
    question: str


def plan_domains(state: ResearchState) -> dict:
    """Identifies specialist verticals to query in parallel."""
    return {"domains": ["security", "performance", "cost"]}


def fan_out_specialists(state: ResearchState) -> list[Send]:
    """Spawns one specialist node invocation per domain."""
    return [
        Send("specialist_worker", {"domain": domain, "question": state["question"]})
        for domain in state["domains"]
    ]


def specialist_worker(state: WorkerInput) -> dict:
    """Independent worker isolated from sibling outputs."""
    report = f"[{state['domain'].upper()}] Key insight for: {state['question']}"
    return {"reports": [report]}


def synthesize(state: ResearchState) -> dict:
    """Merges all parallel specialist reports into one unified response."""
    joined = "\n".join(sorted(state["reports"]))
    return {"final_answer": f"Synthesized Report:\n{joined}"}


builder = StateGraph(ResearchState)
builder.add_node("plan_domains", plan_domains)
builder.add_node("specialist_worker", specialist_worker)
builder.add_node("synthesize", synthesize)

builder.add_edge(START, "plan_domains")
builder.add_conditional_edges("plan_domains", fan_out_specialists, ["specialist_worker"])
builder.add_edge("specialist_worker", "synthesize")
builder.add_edge("synthesize", END)

app = builder.compile()
out = app.invoke({"question": "Should we deploy multi-agent RAG?", "domains": [], "reports": [], "final_answer": ""})
print(out["final_answer"])
```

**Why this matters:** Because `reports` uses `operator.add`, all three `specialist_worker` executions run concurrently in **one super-step** without raising `InvalidUpdateError`.

---

### 6.3 Example 3: Subgraph Encapsulation & Escalation (`wrapper` + `Command.PARENT`)

Shows **schema isolation** between a parent graph and a specialist subgraph using a wrapper node, followed by direct subgraph escalation via `graph=Command.PARENT`.

```python
from typing import Literal, TypedDict
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command


class SubgraphState(TypedDict):
    task: str
    raw_scratchpad: str
    summary: str
    needs_escalation: bool


def sub_research(state: SubgraphState) -> dict:
    noisy_logs = f"Raw fetched chunks for '{state['task']}' (10,000 tokens...)"
    escalate = "legal" in state["task"].lower()
    return {
        "raw_scratchpad": noisy_logs,
        "summary": f"Concise brief on '{state['task']}'.",
        "needs_escalation": escalate,
    }


sub_builder = StateGraph(SubgraphState)
sub_builder.add_node("sub_research", sub_research)
sub_builder.add_edge(START, "sub_research")
sub_builder.add_edge("sub_research", END)
research_subgraph = sub_builder.compile()


class ParentState(TypedDict):
    request: str
    notes: list[str]
    final_output: str


def run_research_team(
    state: ParentState,
) -> Command[Literal["legal_review", "finalize"]]:
    """Wrapper node transforms parent schema <-> private subgraph schema and escalates safely."""
    sub_result = research_subgraph.invoke(
        {
            "task": state["request"],
            "raw_scratchpad": "",
            "summary": "",
            "needs_escalation": False,
        }
    )
    # raw_scratchpad stays completely private!
    target = "legal_review" if sub_result["needs_escalation"] else "finalize"
    return Command(
        update={"notes": [*state["notes"], sub_result["summary"]]},
        goto=target,
    )


def legal_review(state: ParentState) -> dict:
    return {"final_output": f"Escalated to Legal with brief: {state['notes']}"}


def finalize(state: ParentState) -> dict:
    return {"final_output": f"Completed: {state['notes']}"}


parent_builder = StateGraph(ParentState)
parent_builder.add_node("run_research_team", run_research_team)
parent_builder.add_node("legal_review", legal_review)
parent_builder.add_node("finalize", finalize)
parent_builder.add_edge(START, "run_research_team")
parent_builder.add_edge("legal_review", END)
parent_builder.add_edge("finalize", END)

parent_app = parent_builder.compile()
print(parent_app.invoke({"request": "Review vendor legal SLA", "notes": [], "final_output": ""}))
```

When a subgraph **shares state keys** with the parent and is **mounted directly as a node**, you can escalate straight out of the subgraph using `graph=Command.PARENT`:

```python
def escalate_from_mounted_subgraph(state: dict) -> Command:
    return Command(
        update={"notes": [state["summary"]]},
        goto="legal_review",
        graph=Command.PARENT,
    )

# Mounted directly: parent_builder.add_node("research_team", mounted_subgraph)
```

---

### 6.4 Example 4: Replacing Stubs with Real LLM Structured Routing

In production, use `with_structured_output` so the supervisor's routing decision is **schema-guaranteed** rather than parsed with brittle regex.

```python
from typing import Literal
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI


class RouteDecision(BaseModel):
    next_agent: Literal["researcher", "writer", "reviewer", "FINISH"] = Field(
        description="The specialist agent that should act next, or FINISH if complete."
    )
    reasoning: str = Field(description="Brief justification for the routing decision.")


# Structured router call (requires OPENAI_API_KEY)
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
router_llm = llm.with_structured_output(RouteDecision)
# decision: RouteDecision = router_llm.invoke(messages)
```

---

## 7. 🌍 Real-World Use Cases & Examples

| Industry / Domain | Multi-Agent Team Structure | Why Single-Agent Struggles | Pattern Used |
| :--- | :--- | :--- | :--- |
| **Software Engineering Copilots** | Planner → Coder → Terminal/Test Runner → Security Reviewer | Coding and adversarial reviewing require opposite mindsets & clean context | Supervisor + Evaluator-Optimizer |
| **Deep Research & Market Intelligence** | Query Decomposer → N Parallel Web/PDF Researchers → Fact-Checker → Report Writer | Sequential searches are slow and raw HTML fills the context window | Router (`Send`) + Supervisor |
| **Enterprise Customer Support** | Triage → Billing / Orders / Technical / Escalation (with HITL approval) | Too many backend APIs + refund policies cause tool-selection errors | Network / Handoffs + HITL |
| **Financial & Compliance Analysis** | Data Extractor → Risk Modeler → Regulatory Checker → Memo Writer | High-stakes outputs demand traceable checks against policy documents | Hierarchical + Evaluator-Optimizer |
| **Healthcare / Clinical Triage** | Intake → Symptom Retriever → Drug-Interaction Checker → Clinician Gate | Safety rules require hard separation of retrieval and human approval | Parallel Fan-Out + HITL |
| **Data & BI Analytics** | Schema Explorer → SQL Generator → Query Executor → Chart/Insight Narrator | SQL errors need isolated retry loops without corrupting business reasoning | Supervisor + Bounded Retry Cycle |

---

## 8. ✅ Advantages & ⚠️ Limitations

### 8.1 Advantages

- **🎯 Higher Accuracy via Specialization:** Narrow prompts and focused toolsets cut hallucinated tool calls and conflicting instructions.
- **🧹 Cleaner Context Engineering:** Subgraphs discard raw intermediate tool noise, combating *context rot*.
- **⚡ True Parallelism:** Independent specialists run concurrently via `Send` or parallel edges.
- **💰 Heterogeneous Model Routing:** Use fast, inexpensive models for triage/routing/extraction and reserve frontier models for synthesis and hard reasoning.
- **🧩 Modularity & Governance:** Separate teams can own, evaluate, version, and secure distinct subgraphs (including least-privilege tool credentials).
- **🛡️ Fine-Grained Safety Gates:** Place `interrupt()` approval checks strictly before high-risk specialists (e.g., refund execution, SQL writes, code deployment).

### 8.2 Limitations & Engineering Challenges

- **💸 Coordination Overhead:** Extra routing LLM calls increase baseline token usage and latency on trivial requests.
- **🐛 Non-Deterministic Error Compounding:** Small errors from upstream agents silently cascade into downstream synthesis.
- **🔄 Loop & Deadlock Risk:** Poor exit criteria create ping-pong handoffs until `recursion_limit` kills the run.
- **🔍 Debugging Complexity:** Root-causing failures requires distributed tracing (e.g., LangSmith) rather than simple `print` logs.
- **📦 State Synchronization Bugs:** Missing reducers cause `InvalidUpdateError`; over-sharing state leaks noise; under-sharing causes agents to repeat work.

### 8.3 Quantitative Analysis Formulas

#### 1. Context Window Token Budget

$$
T_{\text{total}} = T_{\text{sys}} + T_{\text{tools}} + T_{\text{history}} + T_{\text{artifacts}} + T_{\text{output}} \le T_{\text{max}}
$$

Splitting `K` tools evenly across `N` specialist agents reduces tool-schema overhead per LLM call proportionally:

$$
T_{\text{tools, specialist}} \approx \frac{T_{\text{tools, single}}}{N}
$$

#### 2. Multi-Agent Sequential Cost Model

$$
C_{\text{run}} = \sum_{i=1}^{M} \left( T_{\text{in}, i} \cdot p_{\text{in}, i} + T_{\text{out}, i} \cdot p_{\text{out}, i} \right) + C_{\text{coord}}
$$

Where `M` is total agent invocations, `T_in,i` and `T_out,i` are input/output tokens for invocation `i`, `p` represents per-token pricing for that agent's model, and `C_coord` captures router/supervisor orchestration calls.

#### 3. Parallel Speedup (Amdahl's Law)

When a fraction `f` (between `0` and `1`) of work is split across `N` parallel specialist agents via `Send`, theoretical speedup is:

$$
S(N) = \frac{1}{(1 - f) + \frac{f}{N}}
$$

#### 4. End-to-End Reliability (Error Compounding)

For a sequential chain of `M` agents, each succeeding independently with probability `r`:

$$
R_{\text{chain}} = \prod_{i=1}^{M} r_i \approx r^{M}
$$

Example: If `r = 0.95` per agent across `M = 8` sequential steps, unguarded reliability drops to:

$$
R_{\text{chain}} = (0.95)^{8} \approx 0.6634 \quad (66.3\%)
$$

This mathematically explains why **minimizing sequential hops, adding evaluator loops, and using deterministic code between agents** are mandatory in production.

---

## 9. 🚀 Advanced Concepts

### 9.1 Layered Memory Architecture (Short-Term vs. Long-Term)

LangGraph cleanly separates **per-thread execution state** from **cross-thread persistent knowledge**:

```mermaid
flowchart TB
    subgraph Thread["Per-Thread Execution (Checkpointer)"]
        direction LR
        CP["InMemorySaver / PostgresSaver"] --- S1["Messages + Artifacts\n(thread_id scoped)"]
    end
    subgraph Global["Cross-Thread Memory (Store)"]
        direction LR
        ST["InMemoryStore / PostgresStore"] --- S2["User Preferences, Facts,\nLearned Guidelines (namespace scoped)"]
    end
    A1["Agent A"] <--> CP
    A2["Agent B"] <--> CP
    A1 <--> ST
    A2 <--> ST
```

- **Checkpointer Rule:** Compile the **parent graph** with `checkpointer=...`. Subgraphs inherit persistence automatically. Only compile a subgraph with `checkpointer=True` when it must maintain its own independent multi-turn thread history across calls.
- **Cross-Thread Store:** Inject `store: BaseStore` into agent nodes when specialists must share user preferences or institutional facts across different conversations/threads.

### 9.2 Human-in-the-Loop (HITL) Inside Multi-Agent Graphs

Use `interrupt()` inside a high-risk specialist (or a dedicated approval node) so execution pauses durably on the checkpointer until a human responds with `Command(resume=...)`.

```python
from langgraph.types import Command, interrupt


def payment_approval_gate(state: dict) -> Command:
    decision = interrupt(
        {
            "action": "issue_refund",
            "amount_usd": state["amount_usd"],
            "reason": state["reason"],
        }
    )
    if decision.get("approved"):
        return Command(update={"status": "approved"}, goto="execute_refund")
    return Command(update={"status": "rejected"}, goto="notify_rejection")
```

### 9.3 Bounded Loops, Circuit Breakers & Budget Guards

Every cyclic multi-agent graph needs **three independent safety stops**:

1. **Logical Retry Cap:** Track `iteration` in state; exit gracefully when `iteration >= max_iterations`.
2. **Global Token / Cost Budget:** Track cumulative `tokens_used` or `cost_usd` with a reducer and route to a graceful fallback when exceeded.
3. **Runtime Recursion Cap:** Configure `recursion_limit` per `.invoke(..., config={"recursion_limit": 25})` as the final hard circuit breaker.

### 9.4 Fault Tolerance & Idempotency

Because LangGraph replays a node from the start when resuming after a crash or interrupt:

- Keep side-effecting calls (sending emails, charging cards, creating tickets) **idempotent** using deterministic idempotency keys (e.g., `thread_id + step_id`).
- Attach `RetryPolicy` via `builder.add_node("researcher", fn, retry_policy=RetryPolicy(max_attempts=3))` for transient API/network failures.
- Place non-deterministic or costly calls **after** `interrupt()` or inside separate nodes so retries don't duplicate external actions.

### 9.5 Observability & Multi-Agent Evaluation Metrics

Evaluate **both** the final answer and the team's coordination trajectory:

| Metric Category | What to Measure | Practical Check |
| :--- | :--- | :--- |
| **Task Outcome** | Did the team solve the user's request accurately? | Golden dataset + LLM-as-judge rubric |
| **Routing Accuracy** | Did the supervisor/router pick the optimal specialist? | Compare predicted route vs. expected route |
| **Handoff Hygiene** | Any unnecessary bounces or ping-pong loops? | Count hops per task vs. optimal hop count |
| **Context Efficiency** | How many tokens were passed vs. actually used? | Track tokens per resolved task |
| **Latency Breakdown** | Which agent or subgraph dominates p95 latency? | Per-node span timing in LangSmith |
| **Safety & Guardrails** | Did high-risk actions trigger HITL approval? | Adversarial test suite checking `interrupt()` hits |

### 9.6 Model Context Protocol (MCP) & Heterogeneous Agents

Modern multi-agent stacks expose external capabilities via **MCP servers** (via `langchain-mcp-adapters`), letting specialist agents dynamically load domain-scoped toolsets without hardcoding integrations into the graph definition. Always scope each MCP server connection strictly to the specialist that requires it.

### 9.7 Streaming Modes in Multi-Agent Graphs

| `stream_mode` | What Gets Emitted | Best Use Case |
| :--- | :--- | :--- |
| `"updates"` | Per-node partial state diffs as each agent finishes | Progress badges & audit logs |
| `"values"` | Full state snapshot after each super-step | Debugging & state inspectors |
| `"messages"` | Token-by-token LLM chunks with node metadata | Real-time chat UIs (with `subgraphs=True`) |
| `"custom"` | Arbitrary events emitted via `get_stream_writer()` | Showing "Searching papers..." status updates |

Pass `subgraphs=True` to `.stream(..., subgraphs=True)` when you want visibility into intermediate updates happening **inside nested specialist subgraphs**.

---

## 10. 🛡️ Best Practices & Common Mistakes

### 10.1 Production Best Practices Checklist

- ✅ **Start single-agent; earn complexity.** Only split into multiple agents when evaluations prove context pollution, tool confusion, or role conflict.
- ✅ **Constrain routing with structured outputs.** Use `Literal[...]` / Pydantic schemas instead of free-text parsing.
- ✅ **Isolate raw tool traces.** Return clean summaries or typed artifacts out of subgraphs.
- ✅ **Give every agent a single clear contract.** One role, minimal tools, explicit success/handoff criteria.
- ✅ **Always bound every cycle.** Track `iteration` / `hops` and set explicit `recursion_limit`.
- ✅ **Use `temperature=0` on routers/supervisors.** Deterministic routing prevents flaky test suites.
- ✅ **Annotate `Command[Literal[...]]` return types.** Enables static validation and accurate `.get_graph().draw_mermaid()` diagrams.
- ✅ **Unit test nodes in isolation.** Because nodes are plain Python functions mapping `state -> update | Command`, test them with deterministic mock states before end-to-end graph runs.

### 10.2 Common Mistakes & Exact Fixes

| Common Mistake / Error | Symptom / Root Cause | Exact Fix |
| :--- | :--- | :--- |
| **`InvalidUpdateError`** | Two parallel agents updated the same state key with no reducer | Add `Annotated[list[T], operator.add]` or custom reducer, or write distinct keys |
| **`GraphRecursionError`** | Cyclic handoff never hits `END` within `recursion_limit` (default `25`) | Add `iteration`/`hops` counter, hard exit condition, and tune `recursion_limit` |
| **`ValueError: Checkpointer requires thread_id`** | Graph compiled with checkpointer invoked without `thread_id` | Pass `config={"configurable": {"thread_id": "unique-id"}}` |
| **Missing `Command.PARENT` (or misusing it)** | Subgraph emits `goto="parent_node"` without `graph=Command.PARENT`, OR uses `Command.PARENT` inside a manually invoked `.invoke()` wrapper | Use `graph=Command.PARENT` only for directly mounted subgraphs; otherwise return `Command` from the wrapper node |
| **Context Pollution** | Passing entire raw search/SQL `ToolMessage` dumps to the Writer agent | Transform state at subgraph boundary; pass concise summary or typed artifact only |
| **Broken Mermaid Topology** | Supervisor uses `Command` without `Command[Literal[...]]` annotation | Type-hint every `Command`-returning node with all possible target node names |
| **Interrupt Not Resuming** | Calling `.invoke(new_input)` instead of `Command(resume=...)` | Resume paused graph using `app.invoke(Command(resume=value), config=config)` |
| **Non-deterministic Scalar Race** | Parallel branches both overwrite `status: str` | Only one branch owns scalar keys, or merge via reducer / fan-in node |
| **Over-Engineering Simple Flows** | Replacing a 3-step Python pipeline with 4 autonomous LLM agents | Use plain deterministic graph nodes for predictable steps |

---

## 11. 🎯 Interview Preparation Points

| # | Common Interview Question | High-Signal Answer |
| :---: | :--- | :--- |
| 1 | **When should you NOT use a multi-agent system?** | When a deterministic workflow or a single agent with < 8 focused tools meets your accuracy and latency goals. Multi-agent adds coordination cost, latency, and debugging overhead. |
| 2 | **Supervisor vs. Handoffs (Swarm) — how do they differ?** | Supervisor is **hub-and-spoke**: a central coordinator owns routing and final synthesis. Handoffs/Swarm is **peer-to-peer**: the active specialist directly transfers control via `Command(goto=...)` and owns the turn. |
| 3 | **How does `Command` differ from `add_conditional_edges`?** | `add_conditional_edges` only decides the next node from existing state. `Command` atomically combines a **state update** and a **routing decision** (`goto`), and supports `graph=Command.PARENT` for subgraph escalation. |
| 4 | **How do parallel agents avoid overwriting each other's state?** | By declaring **reducers** via `Annotated[T, reducer_fn]` (e.g., `operator.add`, `add_messages`, or custom merge functions). Without a reducer, concurrent writes raise `InvalidUpdateError`. |
| 5 | **What is context isolation and why is it critical?** | Keeping noisy intermediate tool calls and raw scrapes inside a specialist's private/subgraph state and returning only clean summaries or structured artifacts to prevent context rot and token bloat. |
| 6 | **How do you prevent infinite loops in multi-agent systems?** | Three layers: (1) explicit `iteration`/`hops` counter with max threshold in state, (2) schema-constrained routing decisions, and (3) `recursion_limit` runtime circuit breaker. |
| 7 | **How do checkpointers behave with subgraphs?** | Pass the checkpointer on the **parent graph**; subgraphs inherit persistence automatically. Only pass `checkpointer=True` on a subgraph when it needs its own independent multi-turn state history. |
| 8 | **What is `Send` used for?** | Dynamic runtime fan-out (map-reduce): spawns N parallel executions of a target node within the same super-step, each with its own tailored input payload. |
| 9 | **How do you debug & evaluate a multi-agent system?** | Combine end-to-end outcome evals with **trajectory evals** (routing accuracy, hop count, context usage, loop rate) traced per node/subgraph in LangSmith. |
| 10 | **How do you optimize cost in a multi-agent graph?** | Route/classify with small cheap models (`temperature=0`), isolate/compress context at boundaries, parallelize independent reads via `Send`, and reserve frontier models for synthesis or hard reasoning. |

---

## 12. 🧪 Practical Mini-Project: Technical Research & QA Team

This complete, runnable mini-project combines **Supervisor routing**, **specialized worker nodes**, **bounded Evaluator-Optimizer QA loop**, **reducers**, **dynamic `Command` routing**, and **`InMemorySaver` checkpointing**.

### 12.1 Architecture Diagram

```mermaid
flowchart TB
    START((START)) --> SUP["Supervisor\n(Orchestrator)"]
    SUP -->|"needs facts"| RES["Researcher\n(Gathers Notes)"]
    SUP -->|"ready to draft"| WRI["Writer\n(Creates Draft)"]
    SUP -->|"draft ready"| QA["QA Reviewer\n(Scores & Critiques)"]
    RES --> SUP
    WRI --> SUP
    QA --> SUP
    SUP -->|"approved OR max_revisions"| END((END))
```

### 12.2 Complete Runnable Code (`research_team.py`)

```python
import operator
from typing import Annotated, Literal, TypedDict
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command


class ProjectState(TypedDict):
    topic: str
    research_notes: Annotated[list[str], operator.add]
    draft: str
    qa_feedback: str
    qa_passed: bool
    revisions: int
    max_revisions: int
    audit_log: Annotated[list[str], operator.add]


def supervisor(
    state: ProjectState,
) -> Command[Literal["researcher", "writer", "qa_reviewer", "__end__"]]:
    """Central orchestrator deciding the next specialist deterministically."""
    if not state.get("research_notes"):
        return Command(
            update={"audit_log": ["supervisor -> researcher"]},
            goto="researcher",
        )
    if not state.get("draft"):
        return Command(
            update={"audit_log": ["supervisor -> writer"]},
            goto="writer",
        )
    if not state.get("qa_passed") and state.get("revisions", 0) < state.get("max_revisions", 2):
        # If QA already gave feedback, send back to writer; otherwise run QA
        if state.get("qa_feedback") and state["audit_log"][-1].startswith("qa_reviewer"):
            return Command(
                update={"audit_log": ["supervisor -> writer (revision)"]},
                goto="writer",
            )
        return Command(
            update={"audit_log": ["supervisor -> qa_reviewer"]},
            goto="qa_reviewer",
        )
    return Command(
        update={"audit_log": ["supervisor -> END"]},
        goto=END,
    )


def researcher(state: ProjectState) -> dict:
    """Specialist gathering concise facts (raw search traces remain isolated)."""
    notes = [
        f"Fact 1: '{state['topic']}' benefits from isolated specialist state.",
        "Fact 2: Always attach reducers to keys written by parallel nodes.",
    ]
    return {
        "research_notes": notes,
        "audit_log": ["researcher: gathered 2 concise facts"],
    }


def writer(state: ProjectState) -> dict:
    """Specialist turning research notes + optional QA feedback into a draft."""
    revisions = state.get("revisions", 0) + (1 if state.get("qa_feedback") else 0)
    bullet_points = "\n".join(f"- {n}" for n in state["research_notes"])
    checklist_line = (
        "\n\nChecklist: Bounded loops, reducers, and observability configured."
        if state.get("qa_feedback")
        else ""
    )
    draft = f"# Brief: {state['topic']}\n\n{bullet_points}{checklist_line}"
    return {
        "draft": draft,
        "revisions": revisions,
        "audit_log": [f"writer: produced draft (revision #{revisions})"],
    }


def qa_reviewer(state: ProjectState) -> dict:
    """Independent reviewer checking rubric compliance."""
    has_checklist = "Checklist:" in state["draft"]
    if has_checklist:
        return {
            "qa_passed": True,
            "qa_feedback": "Approved: meets all rubric requirements.",
            "audit_log": ["qa_reviewer: APPROVED"],
        }
    return {
        "qa_passed": False,
        "qa_feedback": "Missing production checklist section.",
        "audit_log": ["qa_reviewer: CHANGES_REQUESTED (missing checklist)"],
    }


def build_research_team():
    builder = StateGraph(ProjectState)
    builder.add_node("supervisor", supervisor)
    builder.add_node("researcher", researcher)
    builder.add_node("writer", writer)
    builder.add_node("qa_reviewer", qa_reviewer)

    builder.add_edge(START, "supervisor")
    builder.add_edge("researcher", "supervisor")
    builder.add_edge("writer", "supervisor")
    builder.add_edge("qa_reviewer", "supervisor")

    return builder.compile(checkpointer=InMemorySaver())


if __name__ == "__main__":
    app = build_research_team()
    config = {"configurable": {"thread_id": "lesson-01-demo"}, "recursion_limit": 20}

    final_state = app.invoke(
        {
            "topic": "Multi-Agent Systems in LangGraph",
            "research_notes": [],
            "draft": "",
            "qa_feedback": "",
            "qa_passed": False,
            "revisions": 0,
            "max_revisions": 2,
            "audit_log": [],
        },
        config=config,
    )

    print("=== FINAL DRAFT ===")
    print(final_state["draft"])
    print("\n=== EXECUTION AUDIT LOG ===")
    for entry in final_state["audit_log"]:
        print(" ", entry)
    print("\n=== CHECKPOINTED STATUS ===")
    print("QA Passed:", final_state["qa_passed"], "| Revisions:", final_state["revisions"])
```

### 12.3 Expected Execution Flow

1. `supervisor -> researcher` (collects 2 concise facts)
2. `supervisor -> writer` (writes initial draft, revision `0`)
3. `supervisor -> qa_reviewer` (rejects — missing checklist)
4. `supervisor -> writer (revision)` (adds checklist, revision `1`)
5. `supervisor -> qa_reviewer` (approves!)
6. `supervisor -> END`

### 12.4 Suggested Extensions (Hands-On Exercises)

1. Replace the deterministic `researcher`, `writer`, and `qa_reviewer` bodies with real LLMs (`ChatOpenAI` / `ChatAnthropic` / `ChatGoogleGenerativeAI`).
2. Split `researcher` into two parallel specialists (`web_researcher` + `docs_researcher`) using `Send`.
3. Add a Human-in-the-Loop `interrupt()` gate before publishing the final draft.
4. Save this script under `10-multi-agent-systems/01-multi-agent-fundamentals/code/research_team.py` and write a pytest smoke test under `tests/`.

---

## 13. ⚡ Quick Revision & Visual Roadmap

### 13.1 Key Takeaways (60-Second Cheat Sheet)

- **Multi-agent = graph of specialized nodes/subgraphs** communicating via typed state + reducers.
- **Always earn complexity:** prefer plain workflows → single agent → multi-agent only when evals justify it.
- **Six core topologies:** Supervisor, Router/Parallel, Handoffs/Swarm, Hierarchical Teams, Evaluator-Optimizer, and Hybrid.
- **Context isolation beats context stuffing:** strip noisy intermediate tool logs between specialists.
- **Use `Command` for atomic update + routing**, `Send` for dynamic parallel fan-out, and reducers (`Annotated[T, fn]`) for concurrent writes.
- **Always bound every loop:** combine state `iteration` counters, structured outputs, and `recursion_limit`.
- **Checkpointer goes on the parent graph**; pass `subgraphs=True` when streaming internal subgraph steps.

### 13.2 Essential Primitives & Commands Table

| Primitive / Command | Purpose |
| :--- | :--- |
| `StateGraph(Schema, input_schema=..., output_schema=...)` | Define stateful graph with optional schema isolation |
| `Annotated[list[T], operator.add]` | Safe parallel append reducer |
| `Annotated[list[AnyMessage], add_messages]` | ID-aware chat history reducer |
| `Command(update={...}, goto="node")` | Atomic state update + dynamic handoff |
| `Command(..., goto="parent_node", graph=Command.PARENT)` | Escalate from a mounted subgraph to parent graph |
| `Send("worker", payload)` | Dynamic parallel map-reduce fan-out |
| `interrupt(payload)` / `Command(resume=val)` | Durable Human-in-the-Loop pause & resume |
| `builder.compile(checkpointer=InMemorySaver())` | Compile with persistence for resume & time travel |
| `app.stream(inp, config=cfg, stream_mode="updates", subgraphs=True)` | Stream updates including nested subgraphs |
| `app.get_graph(xray=True).draw_mermaid()` | Export full nested topology as Mermaid diagram |
| `config={"configurable": {"thread_id": "id"}, "recursion_limit": 25}` | Isolate thread state & cap super-steps |

### 13.3 Key Formulas Summary

$$
T_{\text{total}} = T_{\text{sys}} + T_{\text{tools}} + T_{\text{history}} + T_{\text{artifacts}} + T_{\text{output}} \le T_{\text{max}}
$$

$$
S(N) = \frac{1}{(1 - f) + \frac{f}{N}}
$$

$$
R_{\text{chain}} = \prod_{i=1}^{M} r_i \approx r^{M}
$$

$$
C_{\text{run}} = \sum_{i=1}^{M} \left( T_{\text{in}, i} \cdot p_{\text{in}, i} + T_{\text{out}, i} \cdot p_{\text{out}, i} \right) + C_{\text{coord}}
$$

### 13.4 Visual Learning Roadmap (Module 10)

```mermaid
flowchart LR
    L1["01. Fundamentals\n(This Lesson)"] --> L2["02. Supervisor\nPattern"]
    L2 --> L3["03. Hierarchical\nAgents"]
    L3 --> L4["04. Network\nof Agents"]
    L4 --> L5["05. Agent\nHandoffs"]
    L5 --> L6["06. Agent\nCommunication"]
    L6 --> L7["07. Parallel\nAgents (Send)"]
    L7 --> L8["08. Specialized\nAgents"]
    L8 --> L9["09. Agent\nOrchestration"]
    L9 --> L10["10. Design\nPatterns"]
```

---

## 14. 📚 Official Documentation & References

### 14.1 Official LangChain & LangGraph Documentation

| Resource | Description | Link |
| :--- | :--- | :--- |
| **LangGraph Python Overview** | Core concepts, state, nodes, edges, runtime, and quickstart | [docs.langchain.com/oss/python/langgraph/overview](https://docs.langchain.com/oss/python/langgraph/overview) |
| **Workflows & Agents Guide** | Deterministic workflows vs. autonomous agents & orchestration patterns | [docs.langchain.com/oss/python/langgraph/workflows-agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) |
| **Multi-Agent Systems (LangChain Docs)** | Subagents, Handoffs, Routers, Skills, and context engineering patterns | [docs.langchain.com/oss/python/langchain/multi-agent](https://docs.langchain.com/oss/python/langchain/multi-agent) |
| **Graph API Reference Guide** | `StateGraph`, reducers, `Command`, `Send`, conditional edges, recursion limit | [docs.langchain.com/oss/python/langgraph/graph-api](https://docs.langchain.com/oss/python/langgraph/graph-api) |
| **Subgraphs Guide** | Shared vs. disjoint schemas, mounting subgraphs, `Command.PARENT`, persistence | [docs.langchain.com/oss/python/langgraph/use-subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs) |
| **Persistence & Memory** | Checkpointers (`InMemorySaver`, SQLite, Postgres), threads, and `Store` | [docs.langchain.com/oss/python/langgraph/persistence](https://docs.langchain.com/oss/python/langgraph/persistence) |
| **Human-in-the-Loop / Interrupts** | Using `interrupt()` and `Command(resume=...)` inside agent graphs | [docs.langchain.com/oss/python/langgraph/interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts) |
| **Streaming Guide** | `updates`, `values`, `messages`, `custom` modes and `subgraphs=True` | [docs.langchain.com/oss/python/langgraph/streaming](https://docs.langchain.com/oss/python/langgraph/streaming) |
| **LangSmith Observability Docs** | Tracing nested multi-agent graphs, latency profiling, and evaluations | [docs.langchain.com/langsmith/home](https://docs.langchain.com/langsmith/home) |
| **API Reference Portal** | Full Python class & method signatures across LangChain / LangGraph | [reference.langchain.com](https://reference.langchain.com) |

### 14.2 Source Code, Ecosystem & Further Reading

- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
- [LangGraph PyPI Package](https://pypi.org/project/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [Building Effective Agents (Anthropic Engineering Guide)](https://www.anthropic.com/engineering/building-effective-agents)

### 14.3 Related Notes in This Repository

- [Graph API Reference](../../17-reference-and-cheatsheets/graph-api-reference.md)
- [State Management Reference](../../17-reference-and-cheatsheets/state-management-reference.md)
- [Common Errors & Fixes](../../17-reference-and-cheatsheets/common-errors.md)
- [LangGraph Glossary](../../17-reference-and-cheatsheets/glossary.md)
- [Module 10 Overview](../README.md)
- [Lesson 01 References](./references.md)
