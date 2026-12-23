# 01 — Multi-Agent Fundamentals

> Part of [10 — Multi-Agent Systems](../README.md) • Next: [02 — Supervisor Pattern](../02-supervisor-pattern/README.md)

## Overview

This foundational lesson establishes **when, why, and how** to architect multi-agent systems (MAS) in LangGraph. You will learn the four pillars of multi-agent design (**Roles**, **State**, **Topology**, **Protocol**), how LangGraph models agents as nodes and compiled subgraphs on top of a Pregel-inspired BSP runtime, and how to evaluate trade-offs along the **Workflows vs. Agents** spectrum before adding coordination overhead.

## Learning Objectives

- Distinguish deterministic workflows, single agents, structured multi-agent teams, and decentralized peer networks.
- Identify the three scaling bottlenecks that justify multi-agent decomposition: tool overload, context pollution (*context rot*), and conflicting instructions.
- Define clean typed state schemas with reducers and structured inter-agent handoff payloads.
- Build and verify a minimal offline multi-agent pipeline (`researcher` → `writer` → `reviewer` with bounded revision loop).

## Prerequisites

- Familiarity with `StateGraph`, `TypedDict`, `Annotated` reducers, and conditional routing in LangGraph (`>= 1.0.0`).
- Python `>= 3.11` with `langgraph >= 1.0.0` (for executing the script locally).

## Concepts Covered

- Definition of Multi-Agent Systems in LangGraph (agents as nodes and compiled subgraphs)
- Single-agent vs. multi-agent trade-offs and cost/latency multipliers
- Workflows vs. Agents spectrum (chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer, autonomous MAS)
- Core terminology, topology taxonomy, and state/context engineering fundamentals
- Bounded critique/revision loops and deterministic termination guarantees

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 14-section reference guide covering theory, diagrams, code examples, anti-patterns, and interview prep |
| [code/01_multi_agent_fundamentals.py](./code/01_multi_agent_fundamentals.py) | Runnable offline 3-agent (`researcher` → `writer` → `reviewer`) pipeline with bounded revision loop and assertions |
| [references.md](./references.md) | Curated official docs, API references, and current vs. deprecated API guide |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) Sections 1–5 to internalize the scaling thresholds and four pillars.
2. Inspect and run [code/01_multi_agent_fundamentals.py](./code/01_multi_agent_fundamentals.py) to observe state updates and bounded looping.
3. Study Sections 6–12 of [notes.md](./notes.md) for patterns, edge cases, and production trade-offs.

## Run the Example

```bash
python 10-multi-agent-systems/01-multi-agent-fundamentals/code/01_multi_agent_fundamentals.py
```

*(Requires `langgraph >= 1.0.0`. No API keys or network connection needed.)*

## Exercises Overview & Expected Outcomes

The exercises progress from evaluating single- vs. multi-agent decomposition (Beginner), to adding a role-routing gate with structured handoff artifacts (Intermediate), to building a full budget-guarded 4-agent team with failure fallbacks and unit assertions (Advanced).
