# 03 — Hierarchical Agents

> ← [02 — Supervisor Pattern](../02-supervisor-pattern/README.md) • [Module Home](../README.md) • [04 — Network of Agents](../04-network-of-agents/README.md) →

## Overview

When a flat supervisor outgrows 6–8 workers, **Hierarchical Agent Teams** organize capabilities into multi-level trees of **compiled LangGraph subgraphs**. A top-level executive supervisor delegates domain objectives to mid-level team leads, keeping prompts focused, raw scratchpads private, and teams independently testable.

## Learning Objectives

- Compose multi-level `StateGraph` hierarchies using compiled subgraphs.
- Choose cleanly between **direct subgraph mounting** (shared keys + `Command.PARENT`) and **wrapper-node state mapping** (strict isolation).
- Understand subgraph checkpoint inheritance and nested streaming via `stream(..., subgraphs=True)`.
- Enforce clean escalation contracts when a mid-level team encounters blockers.

## Prerequisites

- [02 — Supervisor Pattern](../02-supervisor-pattern/README.md)
- Familiarity with `StateGraph`, `TypedDict`, reducers, and `Command`.

## Concepts Covered

- Tree-shaped agent organizations (2–3 levels max)
- Private subgraph state schemas and adapter wrappers
- `Command(update=..., goto=..., graph=Command.PARENT)` upward routing
- Subgraph checkpointing propagation (`compile()` vs. `checkpointer=True/False`)
- Team-level observability and isolated unit testing

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section guide with nested Mermaid architecture, subgraph APIs, pitfalls, and interview Q&As |
| [code/01_hierarchical_agents.py](./code/01_hierarchical_agents.py) | Runnable offline parent supervisor coordinating two isolated team subgraphs (`research_team` & `delivery_team`) plus `Command.PARENT` helper |
| [references.md](./references.md) | Official subgraph and multi-agent docs plus API version matrix |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) Sections 1–6 to see how parent/child schemas map across supersteps.
2. Run [code/01_hierarchical_agents.py](./code/01_hierarchical_agents.py) and verify private keys do not leak to the parent state.
3. Review Sections 8 and 14 for `Command.PARENT` rules and checkpointer nuances.

## Run the Example

```bash
python 10-multi-agent-systems/03-hierarchical-agents/code/01_hierarchical_agents.py
```

*(Requires `langgraph >= 1.0.0`. Zero API keys or network required.)*

## Exercises Overview & Expected Outcomes

Exercises cover adding a third `compliance_team` subgraph (Beginner), converting a direct subgraph to escalate upward using `Command.PARENT` (Intermediate), and implementing nested failure recovery with `stream(subgraphs=True)` trace collection (Advanced).
