# 02 — Supervisor Pattern

> ← [01 — Multi-Agent Fundamentals](../01-multi-agent-fundamentals/README.md) • [Module Home](../README.md) • [03 — Hierarchical Agents](../03-hierarchical-agents/README.md) →

## Overview

The **Supervisor Pattern** places a central coordinator node between the user's goal and a team of specialist workers. Every routing decision, context handoff, retry limit, and completion check flows through one auditable hub, making it the workhorse architecture for enterprise multi-agent workflows.

## Learning Objectives

- Design a hub-and-spoke multi-agent topology using `StateGraph` and `Command[Literal[...]]`.
- Compare the **Command/Router Supervisor** and **Subagent-as-Tool (`create_agent`) Supervisor** implementations.
- Pass scoped task briefs to workers and return compact structured results to prevent context rot.
- Enforce `max_steps` and per-worker completion tracking so delegation loops terminate gracefully.

## Prerequisites

- [01 — Multi-Agent Fundamentals](../01-multi-agent-fundamentals/README.md)
- Familiarity with `TypedDict`, `Annotated` reducers, and `Command(update=..., goto=...)`.

## Concepts Covered

- Hub-and-spoke orchestration and structured routing decisions
- Worker isolation via distilled `WorkerResult` artifacts
- Separating routing (`supervisor`) from prose generation (`synthesizer`)
- Hard step limits, retry guards, and graceful partial synthesis
- Scaling limits (when to graduate to Hierarchical Teams)

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section guide covering architecture, APIs, Mermaid diagrams, anti-patterns, and interview Q&As |
| [code/01_supervisor_pattern.py](./code/01_supervisor_pattern.py) | Runnable offline hub-and-spoke supervisor routing `researcher`, `analyst`, `writer`, and `synthesizer` |
| [references.md](./references.md) | Curated official docs and current vs. deprecated API matrix |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) Sections 1–6 to understand hub-and-spoke execution and internal supersteps.
2. Run [code/01_supervisor_pattern.py](./code/01_supervisor_pattern.py) and trace both happy-path and `max_steps` scenarios.
3. Review Sections 14–16 for common routing failures and supervisor-vs-handoff trade-offs.

## Run the Example

```bash
python 10-multi-agent-systems/02-supervisor-pattern/code/01_supervisor_pattern.py
```

*(Requires `langgraph >= 1.0.0`. Zero API keys or network required.)*

## Exercises Overview & Expected Outcomes

Exercises progress from adding a new `security_reviewer` worker (Beginner), to handling transient worker errors with per-worker retry budgets (Intermediate), to building a dynamic intent-based supervisor with a HITL-style approval flag (Advanced).
