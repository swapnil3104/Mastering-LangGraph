# 09 — Agent Orchestration

> ← [08 — Specialized Agents](../08-specialized-agents/README.md) • [Module Home](../README.md) • [10 — Multi-Agent Design Patterns](../10-multi-agent-design-patterns/README.md) →

## Overview

**Agent Orchestration** coordinates multi-step goals as a **typed Task DAG** using the **Plan-Execute-Replan** architecture. Independent ready steps execute concurrently in waves via `Send()`, completed work is preserved in a keyed upsert reducer, failures trigger bounded surgical replanning, and global guards (`max_waves`, `max_replans`, `cancelled`) prevent runaway loops.

## Learning Objectives

- Model multi-step dependencies using `PlanStep` DAGs and pure `merge_steps_by_id` upsert reducers.
- Schedule ready execution waves in parallel with `Send()` while honoring `depends_on` prerequisites.
- Detect cycles, stalled/blocked dependencies, and cancellation flags before wasting tokens.
- Implement bounded **Plan-Execute-Replan** recovery preserving already completed work.

## Prerequisites

- [07 — Parallel Agents](../07-parallel-agents/README.md)
- [08 — Specialized Agents](../08-specialized-agents/README.md)

## Concepts Covered

- Plan-Execute-Replan control-plane lifecycle
- DAG readiness scheduling and cycle detection
- Keyed upsert reducers for parallel wave updates
- Transient retry vs. semantic replanning
- Cancellation, deadlocks, and budget termination

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section guide covering DAG orchestration, Mermaid lifecycle diagram, replanning, retries, and interview Q&As |
| [code/01_agent_orchestration.py](./code/01_agent_orchestration.py) | Runnable offline DAG Plan-Execute-Replan demo with parallel waves, failure replanning, cycle check, and cancellation |
| [references.md](./references.md) | Official docs and current vs. deprecated API matrix |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) Sections 1–6 to understand wave scheduling vs. flat fan-out.
2. Run [code/01_agent_orchestration.py](./code/01_agent_orchestration.py) and trace Waves 1–4 plus the replan step.
3. Study Sections 8 and 14 for cycle detection, upsert reducers, and retry-vs-replan rules.

## Run the Example

```bash
python 10-multi-agent-systems/09-agent-orchestration/code/01_agent_orchestration.py
```

*(Requires `langgraph >= 1.0.0`. Zero API keys or network required.)*

## Exercises Overview & Expected Outcomes

Exercises progress from adding an `unknown_dependency` validator to `validate_plan()` (Beginner), to enforcing a `max_waves` ceiling that stops cleanly with partial outcomes (Intermediate), to building a checkpoint-resumable multi-wave orchestrator using `InMemorySaver` (Advanced).
