# 07 — Building AI Agents

> **Status:** Complete — All 10 subtopics include comprehensive notes, offline-runnable Python examples (`langgraph>=1.0.0`), exercises, and curated references.

Master single-agent and orchestrated agent architectures in **LangGraph 1.x** and **LangChain 1.x** from first principles: from the core **LLM ↔ Tool loop** and **ReAct**, through **custom `StateGraph` agents**, **bounded execution loops**, **Plan-and-Execute**, **Reflection / Self-Critique**, **Supervisory routing**, and **production agent design patterns**.

> **API Note (`>=1.0.0`):** LangChain's `create_agent` (`from langchain.agents import create_agent`) replaces the deprecated `langgraph.prebuilt.create_react_agent` (slated for removal in v2.0). Lower-level graph primitives — `StateGraph`, `ToolNode`, `tools_condition`, `MessagesState`, and `Command` — remain core, stable building blocks in LangGraph 1.x.

---

## Learning Objectives

By the end of this module, you will be able to:

1. Distinguish **deterministic workflows** from **dynamic AI agents** and choose the simplest architecture that solves the task.
2. Implement **ReAct** and **tool-using agents** with both high-level `langchain.agents.create_agent` (with middleware hooks) and explicit `StateGraph` + `ToolNode` + `tools_condition` loops.
3. Design **custom agent state schemas**, reducers, dynamic routing with `Command`, and structured output contracts.
4. Enforce **loop safety and termination** using `recursion_limit`, call budgets, cycle detection, and stop conditions.
5. Build **Plan-and-Execute**, **Reflection / Self-Critique**, and **Supervisor-routed** architectures for complex, multi-step tasks.
6. Apply **production design patterns** (orchestrator-worker, evaluator-optimizer, routing, parallelization, guardrails, observability, and offline deterministic testing).

---

## Prerequisites

- **Modules completed:**
  - `01`–`05`: LangGraph core (`StateGraph`, nodes, edges, conditional routing, reducers, `Command`)
  - [06 — Tools and Tool Calling](../06-tools-and-tool-calling/README.md) (`@tool`, Pydantic schemas, `ToolNode`, `tools_condition`, error handling)
- **Python:** 3.10+ (type hints, `TypedDict`, Pydantic v2, dataclasses)
- **Packages:** `langgraph>=1.0.0`, `langchain>=1.0.0`, `langchain-core>=1.0.0` (all code examples in this module run **offline** with deterministic fake/mock chat models — no API keys required)

---

## Module Architecture Overview

```mermaid
flowchart TD
    A["01 Agent Fundamentals<br/>Workflows vs Agents"] --> B["02 ReAct Agent<br/>Think - Act - Observe"]
    B --> C["03 Tool-Using Agent<br/>Selection, Validation, Errors"]
    C --> D["04 Custom Agent<br/>StateGraph, Middleware, Command"]
    D --> E["05 Agent Loops<br/>Recursion Limits & Stop Conditions"]
    E --> F["06 Agent Planning<br/>Plan-and-Execute & Re-Planning"]
    F --> G["07 Agent Execution<br/>Tool Execution, Retries, Sandboxing"]
    G --> H["08 Agent Reflection<br/>Generator - Critic Refinement"]
    H --> I["09 Agent Supervision<br/>Guardrails, Approval & Routing"]
    I --> J["10 Agent Design Patterns<br/>Composing Production Systems"]
```

---

## Subtopic Navigation

| # | Folder | Topic Focus | Notes | Runnable Example | Exercises | References |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: |

---

## Recommended Learning Sequence

1. **Foundations (01 → 03):** Start with `01-agent-fundamentals` to decide *when* an agent is warranted, build your first transparent loop in `02-react-agent`, and harden tool selection and error handling in `03-tool-using-agent`.
2. **Control & Safety (04 → 05):** Move to `04-custom-agent` for custom state schemas, `Command` routing, and middleware, then lock down termination guarantees in `05-agent-loops`.
3. **Deliberation & Execution (06 → 08):** Separate strategy from execution in `06-agent-planning` and `07-agent-execution`, then add iterative quality loops in `08-agent-reflection`.
4. **Oversight & Synthesis (09 → 10):** Introduce supervisory routing and policy guardrails in `09-agent-supervision`, and finish by composing complete, production-ready architectures in `10-agent-design-patterns`.

---

## Expected Outcomes

After completing the notes, runnable examples, and exercises in all 10 folders, you will have:

- 10 offline-verifiable reference implementations built with `langgraph>=1.0.0` primitives (`StateGraph`, `ToolNode`, `tools_condition`, `MessagesState`, `Command`).
- A practical framework for choosing between **workflows**, **ReAct**, **Plan-and-Execute**, **Reflection**, and **Supervised** systems.
- Reusable safety patterns: recursion limits, call budgets, retry policies, schema validation, and escalation paths.
- Strong interview readiness across agent architecture, trade-offs, internal execution mechanics, and debugging.

---

## Official Documentation & References

- [LangChain Agents (`create_agent`)](https://docs.langchain.com/oss/python/langchain/agents)
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents)
- [ReAct: Synergizing Reasoning and Acting in Language Models (Yao et al., 2022)](https://arxiv.org/abs/2210.03629)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

---

[Previous: 06-tools-and-tool-calling](../06-tools-and-tool-calling/README.md) • [Next: 08-memory-and-persistence](../08-memory-and-persistence/README.md)
