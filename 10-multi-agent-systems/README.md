# 🤝 10 — Multi-Agent Systems

> **Status:** ✅ Complete — Comprehensive notes, runnable offline `langgraph >= 1.0.0` examples, and curated references across all 10 lessons.

Architect collaborating AI agent teams in LangGraph: **Fundamentals**, **Supervisor**, **Hierarchical Teams**, **Network of Agents**, **Agent Handoffs**, **Inter-Agent Communication**, **Parallel Execution**, **Specialized Agents**, **Orchestration**, and **Production Design Patterns** using `StateGraph`, subgraphs, `Command`, `Send`, typed reducers, and context isolation.

---

## 🎯 Module Overview

A single ReAct agent works well with 3–8 focused tools and short contexts, but degrades under **tool overload**, **context rot**, **conflicting instructions**, and **lack of model specialization**. This module takes you from first principles to production-grade multi-agent architectures built on LangGraph's Pregel-inspired Bulk Synchronous Parallel (BSP) runtime.

### Learning Objectives

By the end of this module, you will be able to:

- Decide objectively when a **deterministic workflow**, **single agent**, or **multi-agent architecture** is the right fit.
- Build **Supervisor**, **Hierarchical Subgraph**, **Network**, and **Handoff** topologies using `Command(update=..., goto=..., graph=Command.PARENT)`.
- Design **context-isolated** state contracts with private vs. shared schemas, typed reducers, and structured handoff payloads.
- Run parallel specialist fan-out/fan-in workflows safely with `Send` and pure commutative reducers.
- Prevent **ping-pong loops**, **infinite delegation**, **token blowup**, and **silent state corruption** with explicit step guards and routing contracts.
- Compose **Evaluator-Optimizer**, **Map-Reduce**, **Router-Worker**, **Blackboard**, and **HITL-gated** multi-agent design patterns.

### Prerequisites

- Completed [09 — Human-in-the-Loop](../09-human-in-the-loop/README.md) (or familiarity with `interrupt`, `Command(resume=...)`, and checkpointing).
- Comfort with `StateGraph`, `TypedDict`, `Annotated` reducers, conditional edges, and `langgraph >= 1.0.0` basics.
- Python `>= 3.11` with `langgraph >= 1.0.0` and `langchain >= 1.0.0` installed to execute the offline examples locally.

---

## 🗺️ Multi-Agent Architecture Overview

```mermaid
flowchart TB
    U["User Request"] --> ORCH["Orchestrator / Supervisor"]
    ORCH -->|"Command(goto=...)"| T1["Team Subgraph A\n(Research & Retrieval)"]
    ORCH -->|"Send(...) fan-out"| P1["Parallel Specialist 1"]
    ORCH -->|"Send(...) fan-out"| P2["Parallel Specialist 2"]
    T1 <-->|"Scoped State /\nHandoff Payload"| T2["Team Subgraph B\n(Coding & QA)"]
    P1 --> SYN["Reducer Merge &\nSynthesizer"]
    P2 --> SYN
    T2 --> SYN
    SYN --> OUT["Final Verified Output"]
```

---

## 📚 Module Navigation

| # | Subtopic Folder | Focus Area | Key Contents |
| :---: | :--- | :--- | :--- |
| 01 | [01-multi-agent-fundamentals/](./01-multi-agent-fundamentals/README.md) | Single vs. multi-agent trade-offs, pillars, workflows vs. agents spectrum | [Notes](./01-multi-agent-fundamentals/notes.md) · [Code](./01-multi-agent-fundamentals/code/01_multi_agent_fundamentals.py) · [Refs](./01-multi-agent-fundamentals/references.md) |
| 02 | [02-supervisor-pattern/](./02-supervisor-pattern/README.md) | Central LLM/router supervisor delegating to specialist workers | [Notes](./02-supervisor-pattern/notes.md) · [Code](./02-supervisor-pattern/code/01_supervisor_pattern.py) · [Refs](./02-supervisor-pattern/references.md) |
| 03 | [03-hierarchical-agents/](./03-hierarchical-agents/README.md) | Multi-level compiled subgraphs, state mapping, and `Command.PARENT` | [Notes](./03-hierarchical-agents/notes.md) · [Code](./03-hierarchical-agents/code/01_hierarchical_agents.py) · [Refs](./03-hierarchical-agents/references.md) |
| 04 | [04-network-of-agents/](./04-network-of-agents/README.md) | Decentralized peer-to-peer routing with ping-pong & budget guards | [Notes](./04-network-of-agents/notes.md) · [Code](./04-network-of-agents/code/01_network_of_agents.py) · [Refs](./04-network-of-agents/references.md) |
| 05 | [05-agent-handoffs/](./05-agent-handoffs/README.md) | Explicit handoff tools, `Command(goto=...)`, state transfer & return hygiene | [Notes](./05-agent-handoffs/notes.md) · [Code](./05-agent-handoffs/code/01_agent_handoffs.py) · [Refs](./05-agent-handoffs/references.md) |
| 06 | [06-agent-communication/](./06-agent-communication/README.md) | Shared vs. private schemas, message filtering, envelopes & context isolation | [Notes](./06-agent-communication/notes.md) · [Code](./06-agent-communication/code/01_agent_communication.py) · [Refs](./06-agent-communication/references.md) |
| 07 | [07-parallel-agents/](./07-parallel-agents/README.md) | Static fan-out, dynamic `Send` map-reduce, deterministic reducer merges | [Notes](./07-parallel-agents/notes.md) · [Code](./07-parallel-agents/code/01_parallel_agents.py) · [Refs](./07-parallel-agents/references.md) |
| 08 | [08-specialized-agents/](./08-specialized-agents/README.md) | Role design, scoped toolsets, model tiering, `context_schema` & `create_agent` | [Notes](./08-specialized-agents/notes.md) · [Code](./08-specialized-agents/code/01_specialized_agents.py) · [Refs](./08-specialized-agents/references.md) |
| 09 | [09-agent-orchestration/](./09-agent-orchestration/README.md) | Plan-Execute-Replan, dynamic DAGs, retries, budgets, and cancellation | [Notes](./09-agent-orchestration/notes.md) · [Code](./09-agent-orchestration/code/01_agent_orchestration.py) · [Refs](./09-agent-orchestration/references.md) |
| 10 | [10-multi-agent-design-patterns/](./10-multi-agent-design-patterns/README.md) | Capstone pattern catalog, Evaluator-Optimizer, Blackboard, Debate & selection guide | [Notes](./10-multi-agent-design-patterns/notes.md) · [Code](./10-multi-agent-design-patterns/code/01_multi_agent_design_patterns.py) · [Refs](./10-multi-agent-design-patterns/references.md) |

---

## 🧭 Recommended Learning Sequence

1. **Foundations (`01`)** — Master when *not* to use multi-agent, core terminology, and the four pillars.
2. **Core Topologies (`02` → `03` → `04`)** — Build centralized Supervisors, multi-level Hierarchical Subgraphs, and decentralized Agent Networks.
3. **Mechanics & Hygiene (`05` → `06`)** — Implement clean Handoffs (`Command`) and strict Communication/Context Isolation contracts.
4. **Concurrency & Specialization (`07` → `08`)** — Scale throughput with parallel `Send` fan-out and tailor prompts, tools, and models per role.
5. **Orchestration & Architecture (`09` → `10`)** — Combine dynamic planning, failure recovery, and proven production design patterns into a capstone mental model.

---

## ✅ Expected Outcomes

After completing all 10 lessons and exercises, you will have:

- 10 runnable, zero-API-key reference scripts illustrating every core LangGraph multi-agent primitive.
- Practical fluency with `StateGraph`, compiled subgraphs, `Command(update=..., goto=..., graph=Command.PARENT)`, `Send`, custom reducers, and `context_schema`.
- A production checklist covering recursion limits, ping-pong detection, token/cost budgets, context isolation, and observability.

---

## 📖 Official Documentation & Module Navigation

- [LangChain Multi-Agent Overview](https://docs.langchain.com/oss/python/langchain/multi-agent)
- [LangGraph Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs)
- [LangGraph Graph API (`Command`, `Send`, Reducers)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

---

[← Previous: 09-human-in-the-loop](../09-human-in-the-loop/README.md) • [Next: 11-rag-with-langgraph →](../11-rag-with-langgraph/README.md)
