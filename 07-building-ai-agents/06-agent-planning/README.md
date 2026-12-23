# 06 — Agent Planning

> Part of [07 — Building AI Agents](../README.md).

## Overview

Pure ReAct agents think one step at a time, which works for 2–4 hops but often drifts or repeats work on complex, multi-step goals. **Agent Planning** separates **high-level strategy** (*what* steps are needed) from **step execution** (*how* each step runs), using **Plan-and-Execute** and **Re-Planning** loops inside LangGraph.

## Learning Objectives

- Contrast **single-step ReAct** with **Plan-and-Execute** architectures.
- Model structured plans (`plan`, `completed_steps`, `replan_count`) in LangGraph state.
- Implement a **dynamic re-planner** that updates remaining steps after surprises or new observations.
- Know how to pair a stronger planner model with a faster, cheaper executor model.

## Prerequisites

- [02 — ReAct Agent](../02-react-agent/README.md)
- [05 — Agent Loops](../05-agent-loops/README.md)
- Python 3.10+ and `langgraph>=1.0.0`

## Concepts Covered

- Plan-and-Execute pattern
- Structured plans (Pydantic / TypedDict step lists)
- Dynamic re-planning vs. static plan execution
- Cost/latency optimization (strong planner + cheap executor)
- Re-plan limits to prevent planning churn

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section deep dive into Plan-and-Execute, re-planning, Mermaid diagram, and Q&A |
| [code/01_agent_planning.py](./code/01_agent_planning.py) | Offline Plan-and-Execute + dynamic Re-Planner graph built with `StateGraph` & `Command` |
| [references.md](./references.md) | Official LangGraph docs, Anthropic guide, and planning papers |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) sections 1–6 to see how planning, execution, and re-planning interact.
2. Run [code/01_agent_planning.py](./code/01_agent_planning.py) and observe how the re-planner dynamically inserts a remediation step.

## Running the Example

```bash
python code/01_agent_planning.py
```

*(Requires `langgraph>=1.0.0` and `langchain-core>=1.0.0`. No API keys or network required.)*

## Exercises Overview & Expected Outcomes

- **Beginner:** Define a Pydantic `PlanStep` schema with `id`, `description`, `depends_on`, and `status`.
- **Intermediate:** Skip already-completed steps safely when re-planning so no duplicate work runs.
- **Advanced:** Add a topological scheduler that runs independent plan steps in parallel using `Send`.

## Official Documentation

- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Graph API (`StateGraph`, `Command`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents)
