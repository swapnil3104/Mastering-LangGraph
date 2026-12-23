# 04 — Custom Agent

> Part of [07 — Building AI Agents](../README.md).

## Overview

Prebuilt harnesses like `langchain.agents.create_agent` cover standard tool-calling loops brilliantly — especially with `middleware` hooks — but production applications frequently need **custom state fields**, **domain-specific pre/post-processing nodes**, **explicit `Command` routing**, and **structured final responses**. This lesson shows when and how to drop down to a custom `StateGraph` agent.

## Learning Objectives

- Extend `MessagesState` with typed domain state and reducers.
- Add **pre-model** (input guard / context enrichment) and **post-model** (structured output formatting) nodes around the core loop.
- Use `Command(update=..., goto=...)` for atomic state updates plus dynamic routing.
- Decide cleanly between `create_agent` + `middleware` vs. a custom `StateGraph`.

## Prerequisites

- [02 — ReAct Agent](../02-react-agent/README.md)
- [03 — Tool-Using Agent](../03-tool-using-agent/README.md)
- Python 3.10+ and `langgraph>=1.0.0`

## Concepts Covered

- Custom `State` subclassing `MessagesState` with `Annotated` reducers
- Pre-processing & input guardrail nodes
- Dynamic control flow using `langgraph.types.Command`
- Dedicated finalizer / response-formatter node
- Comparison with `langchain.agents.create_agent` middleware hooks

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section guide to custom `StateGraph` agents, `Command`, middleware, and Q&A |
| [code/01_custom_agent.py](./code/01_custom_agent.py) | Offline custom agent with domain state, pre-guard node, `Command` routing, and structured output |
| [references.md](./references.md) | Official LangGraph/LangChain docs and migration notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) sections 1–8 to compare middleware hooks vs. custom graph topology.
2. Run [code/01_custom_agent.py](./code/01_custom_agent.py) and trace the `Command` transitions.

## Running the Example

```bash
python code/01_custom_agent.py
```

*(Requires `langgraph>=1.0.0` and `langchain-core>=1.0.0`. Runs offline with no API keys.)*

## Exercises Overview & Expected Outcomes

- **Beginner:** Add a `tenant_tier` field and inject tier-specific instructions dynamically in the `prepare_context` node.
- **Intermediate:** Enforce a maximum message history window inside a custom pre-model trimmer node without breaking `(AIMessage, ToolMessage)` pairs.
- **Advanced:** Refactor a conditional edge pair into a single `Command(update=..., goto=...)` node and verify identical routing with assertions.

## Official Documentation

- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain Agents (`create_agent`)](https://docs.langchain.com/oss/python/langchain/agents)
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1)
