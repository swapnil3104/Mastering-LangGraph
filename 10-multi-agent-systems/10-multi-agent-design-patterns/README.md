# 10 — Multi-Agent Design Patterns

> ← [09 — Agent Orchestration](../09-agent-orchestration/README.md) • [Module Home](../README.md) • [Next Module: 11 — RAG with LangGraph](../../11-rag-with-langgraph/README.md) →

## Overview

This capstone lesson brings the entire module together into a **production design-pattern catalog and selection matrix**. You will learn how to compose **Router-Worker**, **Parallel Debate (`Send`)**, **Arbiter**, **Evaluator-Optimizer**, **Blackboard**, and **HITL-Gated Executor** patterns cleanly inside a single LangGraph workflow — and when *not* to add extra complexity.

## Learning Objectives

- Select the right multi-agent pattern (or simpler workflow) for any given bottleneck using the Selection Matrix.
- Compose heterogeneous patterns cleanly behind typed state contracts.
- Run independent **Parallel Debate** advocates via `Send()`, synthesize with an **Arbiter**, enforce rubrics via a bounded **Evaluator-Optimizer**, and gate high-risk actions.
- Avoid *pattern tourism*, oscillating rubrics, groupthink, and unbounded loops.

## Prerequisites

- Lessons `01`–`09` in [10 — Multi-Agent Systems](../README.md).
- Familiarity with `StateGraph`, `Send`, `Command`, reducers, and HITL concepts (`09-human-in-the-loop`).

## Concepts Covered

- Full multi-agent design-pattern catalog and complexity ladder
- Router fast-path vs. deep-path branching
- Parallel Debate & Arbiter (avoiding groupthink)
- Bounded Evaluator-Optimizer rubric loops
- Risk / HITL approval gating and production anti-patterns

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section capstone guide with hybrid Mermaid diagram, full pattern selection matrix, anti-patterns, and interview Q&As |
| [code/01_multi_agent_design_patterns.py](./code/01_multi_agent_design_patterns.py) | Runnable offline hybrid demo: Router → Parallel Debate (`Send`) → Arbiter → Evaluator-Optimizer → Risk/HITL Gate |
| [references.md](./references.md) | Curated official docs and current vs. deprecated API matrix |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) Sections 1–6 and bookmark the **Pattern Selection Matrix** (Section 16).
2. Run [code/01_multi_agent_design_patterns.py](./code/01_multi_agent_design_patterns.py) and trace both fast-path and deep-debate/HITL runs.
3. Study Sections 14 and 18 for production anti-patterns and interview readiness.

## Run the Example

```bash
python 10-multi-agent-systems/10-multi-agent-design-patterns/code/01_multi_agent_design_patterns.py
```

*(Requires `langgraph >= 1.0.0`. Zero API keys or network required.)*

## Exercises Overview & Expected Outcomes

Exercises progress from adding a third `cost_advocate` to the parallel debate (Beginner), to upgrading the `risk_gate` with a real `interrupt()` + `InMemorySaver` pause/resume flow (Intermediate), to designing a full **Blackboard** multi-signal convergence mini-graph (Advanced).
