# 08 — Specialized Agents

> ← [07 — Parallel Agents](../07-parallel-agents/README.md) • [Module Home](../README.md) • [09 — Agent Orchestration](../09-agent-orchestration/README.md) →

## Overview

Multi-agent systems unlock real gains when every agent is **genuinely specialized**: one crisp role, least-privilege scoped tools, structured output contracts, right-sized **model tiering**, and immutable `context_schema` permissions. This lesson shows how to declare, validate, route, and cost-optimize a specialist registry in LangGraph `>= 1.0.0`.

## Learning Objectives

- Model agent roles declaratively via an `AgentSpec` registry with explicit capabilities and `read_only` flags.
- Enforce **least-privilege tool scoping** automatically at startup (defense in depth beyond prompt rules).
- Cut inference spend with **model tiering** (`fast`, `balanced`, `reasoning`).
- Instantiate specialists cleanly with `from langchain.agents import create_agent` and `context_schema`.

## Prerequisites

- [07 — Parallel Agents](../07-parallel-agents/README.md)
- Familiarity with `StateGraph`, `Runtime[Ctx]`, and tool-calling agents.

## Concepts Covered

- Five axes of agent specialization
- Declarative `AgentSpec` registry and capability routing
- Startup least-privilege policy validation
- Model tiering and estimated cost accounting
- `context_schema` runtime permission enforcement

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section guide covering role design, model tiering, Mermaid routing diagram, security, and interview Q&As |
| [code/01_specialized_agents.py](./code/01_specialized_agents.py) | Runnable offline demo with `AgentSpec` registry, least-privilege validator, `context_schema`, and cost comparison |
| [references.md](./references.md) | Official docs and current vs. deprecated API matrix |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) Sections 1–6 to understand the five axes of specialization.
2. Run [code/01_specialized_agents.py](./code/01_specialized_agents.py) and inspect the cost savings and policy block assertion.
3. Study Sections 8 and 14 to avoid clone-agent and prompt-only security anti-patterns.

## Run the Example

```bash
python 10-multi-agent-systems/08-specialized-agents/code/01_specialized_agents.py
```

*(Requires `langgraph >= 1.0.0`. Zero API keys or network required.)*

## Exercises Overview & Expected Outcomes

Exercises progress from registering a new `translator` specialist (Beginner), to adding a `budget_cap` ceiling inside `RoleContext` that automatically downgrades `reasoning` to `balanced` (Intermediate), to building a conflict detector verifying no two specialists claim the exact same capability signature (Advanced).
