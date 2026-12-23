# 02 — ReAct Agent

> Part of [07 — Building AI Agents](../README.md).

## Overview

**ReAct (Reasoning + Acting)** is the foundational single-agent pattern that interleaves **reasoning traces** with **external tool calls** and **observations** in a tight feedback loop. This lesson covers the original ReAct paper, compares LangChain 1.x's high-level `create_agent` (which replaces deprecated `langgraph.prebuilt.create_react_agent`) with a transparent `StateGraph` implementation, and demonstrates multi-hop reasoning offline.

## Learning Objectives

- Explain the **Thought → Action → Observation** loop and why interleaving reasoning with acting reduces hallucinations.
- Build a ReAct agent from scratch using `StateGraph`, `MessagesState`, `ToolNode`, and `tools_condition`.
- Know how to use `from langchain.agents import create_agent` with `middleware` hooks instead of deprecated `langgraph.prebuilt.create_react_agent`.
- Inspect and debug multi-hop ReAct message trajectories.

## Prerequisites

- [01 — Agent Fundamentals](../01-agent-fundamentals/README.md)
- Familiarity with `@tool`, `AIMessage.tool_calls`, and `ToolMessage`
- Python 3.10+ and `langgraph>=1.0.0`

## Concepts Covered

- ReAct paper (Yao et al., 2022) and modern native tool-calling ReAct
- Prebuilt `langchain.agents.create_agent` vs. explicit `StateGraph`
- Multi-hop tool chaining (lookup → compute → synthesize)
- Reasoning traces vs. structured tool calls
- Common ReAct failure modes (looping, redundant calls, hallucinated arguments)

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section deep dive into ReAct internals, Mermaid diagram, APIs, and interview Q&A |
| [code/01_react_agent.py](./code/01_react_agent.py) | Offline-runnable multi-hop ReAct agent using `StateGraph` + `ToolNode` + `tools_condition` |
| [references.md](./references.md) | ReAct paper, official LangChain/LangGraph docs, and v1 deprecation guide |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) sections 1–6 to understand how ReAct alternates reasoning and tool execution.
2. Run and step through [code/01_react_agent.py](./code/01_react_agent.py) to inspect the 2-hop reasoning trace.
3. Compare the `StateGraph` approach with `langchain.agents.create_agent` in [notes.md](./notes.md) sections 7–8.

## Running the Example

```bash
python code/01_react_agent.py
```

*(Requires `langgraph>=1.0.0` and `langchain-core>=1.0.0`. Runs completely offline with a deterministic fake chat model.)*

## Exercises Overview & Expected Outcomes

- **Beginner:** Trace every message in a 2-hop ReAct run and annotate Thought, Action, and Observation.
- **Intermediate:** Add a 3rd tool to answer a 3-hop question (lookup region → lookup currency → convert price).
- **Advanced:** Add duplicate tool-call detection so the agent stops if it repeats the exact same call twice.

## Official Documentation

- [ReAct Paper (Yao et al., 2022)](https://arxiv.org/abs/2210.03629)
- [LangChain Agents (`create_agent`)](https://docs.langchain.com/oss/python/langchain/agents)
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1)
