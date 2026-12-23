# 10 — Agent Design Patterns

> Part of [07 — Building AI Agents](../README.md).

## Overview

Real production AI systems rarely use just *one* pattern in isolation. They **compose** deterministic **prompt chaining**, **routing**, **parallelization**, **orchestrator-worker fan-out (`Send`)**, and **evaluator-optimizer reflection** into a single clear, testable `StateGraph`. This capstone lesson brings together the full pattern catalog from Anthropic's *Building Effective Agents* and LangGraph's official workflows-and-agents guide.

## Learning Objectives

- Master all 6 canonical agentic design patterns and their exact selection criteria.
- Implement dynamic **Orchestrator-Worker fan-out/fan-in** using LangGraph's **`Send`** API.
- Compose **routing + orchestrator-worker + evaluator-optimizer** into one cohesive production pipeline.
- Apply a repeatable decision matrix to avoid over-engineering.

## Prerequisites

- Completion of Lessons `01`–`09` in [07 — Building AI Agents](../README.md)
- Python 3.10+ and `langgraph>=1.0.0`

## Concepts Covered

- Prompt Chaining, Routing, Parallelization (Sectioning & Voting)
- Orchestrator-Workers using `langgraph.types.Send`
- Evaluator-Optimizer (Reflection)
- Composing hybrid production architectures
- Pattern selection decision matrix & testing strategy

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section capstone reference covering all 6 agentic design patterns, diagrams, and Q&A |
| [code/01_agent_design_patterns.py](./code/01_agent_design_patterns.py) | Offline capstone combining Routing + Orchestrator-Worker (`Send`) + Evaluator-Optimizer |
| [references.md](./references.md) | Official LangGraph docs, Anthropic guide, and ReAct paper |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) sections 1–7 to map each pattern to its LangGraph primitive.
2. Run [code/01_agent_design_patterns.py](./code/01_agent_design_patterns.py) to observe dynamic `Send` fan-out, fan-in synthesis, and quality verification.

## Running the Example

```bash
python code/01_agent_design_patterns.py
```

*(Requires `langgraph>=1.0.0`. Runs completely offline with zero API keys.)*

## Exercises Overview & Expected Outcomes

- **Beginner:** Pick one real product feature and sketch which 2 patterns compose together cleanly.
- **Intermediate:** Implement a **Voting** parallelization graph that runs 3 independent evaluators and takes majority consensus.
- **Advanced:** Add a bounded revision edge from `evaluator` back to `synthesizer` when a required section is missing.

## Official Documentation

- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents)
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Graph API (`Send`, `Command`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain Agents (`create_agent`)](https://docs.langchain.com/oss/python/langchain/agents)
