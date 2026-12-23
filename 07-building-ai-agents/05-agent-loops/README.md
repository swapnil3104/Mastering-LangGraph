# 05 — Agent Loops

> Part of [07 — Building AI Agents](../README.md).

## Overview

Cyclic execution is what gives agents their power — and what makes **runaway loops** the #1 production incident for naive agent deployments. This lesson teaches defense-in-depth loop control: **`recursion_limit`**, **explicit iteration & tool-call budgets**, **duplicate-call / cycle detection**, **graceful fallback exits**, and LangChain 1.x's call-limit middleware.

## Learning Objectives

- Distinguish hard runtime caps (`GraphRecursionError` via `recursion_limit`) from soft, graceful domain budgets.
- Implement **state-tracked iteration caps** and **duplicate-action cycle detection** inside a `StateGraph`.
- Handle `GraphRecursionError` cleanly as a last-resort outer safety net.
- Configure `ModelCallLimitMiddleware` and `ToolCallLimitMiddleware` when using `langchain.agents.create_agent`.

## Prerequisites

- [02 — ReAct Agent](../02-react-agent/README.md)
- [04 — Custom Agent](../04-custom-agent/README.md)
- Python 3.10+ and `langgraph>=1.0.0`

## Concepts Covered

- Supersteps and `config={"recursion_limit": N}`
- Graceful budget exhaustion vs. crashing with `GraphRecursionError`
- Duplicate tool-call / state-cycle fingerprinting
- Backoff & no-progress detection
- Prebuilt call-limit middleware in LangChain 1.x

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section deep dive into loop safety, budgets, cycle detection, and Q&A |
| [code/01_agent_loops.py](./code/01_agent_loops.py) | Offline demo of max-iteration exit, cycle detection, and hard `GraphRecursionError` catch |
| [references.md](./references.md) | Official LangGraph/LangChain docs and middleware references |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) sections 1–7 to learn the 3 layers of loop protection.
2. Run [code/01_agent_loops.py](./code/01_agent_loops.py) to verify all three termination mechanisms.

## Running the Example

```bash
python code/01_agent_loops.py
```

*(Requires `langgraph>=1.0.0` and `langchain-core>=1.0.0`. No API keys or network required.)*

## Exercises Overview & Expected Outcomes

- **Beginner:** Calculate the exact superstep count for a 3-tool-call ReAct run and verify the minimum `recursion_limit` needed.
- **Intermediate:** Add a `token_budget` counter to state and exit gracefully when simulated tokens exceed the cap.
- **Advanced:** Detect oscillating cycles (`A -> B -> A -> B`) in addition to immediate duplicates (`A -> A`).

## Official Documentation

- [LangGraph Graph API (`recursion_limit`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain Agents (`create_agent` middleware)](https://docs.langchain.com/oss/python/langchain/agents)
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1)
