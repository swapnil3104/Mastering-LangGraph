# 01 — Agent Fundamentals

> Part of [07 — Building AI Agents](../README.md).

## Overview

Before writing complex multi-step loops, you need a crisp mental model of **what makes a system an AI agent** versus a **deterministic workflow**. This lesson establishes the core agent equation (model + tools + loop + state + stop condition), surveys the autonomy spectrum, and shows how to implement both a workflow and a minimal agent side-by-side in LangGraph 1.x.

## Learning Objectives

- Define an AI agent using its five structural components: **reasoning model**, **tools**, **execution loop**, **shared state**, and **termination condition**.
- Distinguish **prompt chaining / routing workflows** from **autonomous tool-calling agents**.
- Select the simplest reliable architecture based on predictability, latency, cost, and task openness.
- Recognize the current `langgraph>=1.0.0` / `langchain>=1.0.0` API surface (`langchain.agents.create_agent` vs `StateGraph`).

## Prerequisites

- Completion of [06 — Tools and Tool Calling](../../06-tools-and-tool-calling/README.md)
- Familiarity with `StateGraph`, `START`, `END`, `MessagesState`, and conditional edges
- Python 3.10+ and `langgraph>=1.0.0` (example runs offline with a deterministic fake chat model)

## Concepts Covered

- Workflows vs. agents (Anthropic's taxonomy)
- The control loop: Perceive → Reason → Act → Observe → Stop
- State accumulation via `MessagesState` and reducers
- Prebuilt agent harness (`create_agent`) vs. explicit `StateGraph`
- Core failure modes: over-agentifying, unbounded loops, missing observability

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section deep dive into agent fundamentals, diagrams, APIs, and interview Q&A |
| [code/01_agent_fundamentals.py](./code/01_agent_fundamentals.py) | Offline-runnable comparison of a deterministic workflow vs. a minimal `StateGraph` agent |
| [references.md](./references.md) | Official LangChain/LangGraph docs, v1 migration notes, and foundational papers |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) sections 1–6 to build the conceptual and architectural model.
2. Inspect and run [code/01_agent_fundamentals.py](./code/01_agent_fundamentals.py) to compare step traces.
3. Read [notes.md](./notes.md) sections 7–19 (APIs, pitfalls, best practices, interview Q&A).

## Running the Example

```bash
python code/01_agent_fundamentals.py
```

*(Requires `langgraph>=1.0.0` and `langchain-core>=1.0.0`. No API keys or network access required — uses a deterministic fake chat model.)*

## Exercises Overview & Expected Outcomes

- **Beginner:** Classify real-world tasks as deterministic workflow vs. agent and justify each choice.
- **Intermediate:** Extend the minimal agent with a second read-only tool and log every state transition.
- **Advanced:** Add a deterministic step counter and stop condition that gracefully exits without raising `GraphRecursionError`.

## Official Documentation

- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangChain Agents (`create_agent`)](https://docs.langchain.com/oss/python/langchain/agents)
- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents)
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1)
