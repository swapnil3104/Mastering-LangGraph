# 15 — Real-World Projects

> **Status:** Complete — 10 end-to-end, offline-runnable LangGraph capstone blueprints and implementations.

Portfolio-grade, production-style **LangGraph (`>=1.0.0`) projects** combining explicit state design, dynamic fan-out (`Send`), routing with `Command`, human-in-the-loop interrupts (`interrupt()`), short-term checkpointing (`InMemorySaver`), cross-session memory (`InMemoryStore`), compiled subgraphs, RAG verification loops, safety guardrails, and observability-ready architecture.

## Overview

This module bridges foundational LangGraph primitives (Modules 01–14) with complete system architectures you would build and defend in production engineering roles. Every project folder contains:

- `README.md` — scope, prerequisites, pattern checklist, run instructions, and outcomes
- `notes.md` — full architecture and engineering blueprint (state schema, internals, Mermaid diagram, API reference, production deployment, trade-offs, troubleshooting, best practices, and system-design interview Q&A)
- `code/01_<project>.py` — deterministic, offline-runnable capstone implementation using `langgraph>=1.0.0` APIs, fake LLMs/tools, and built-in `assert` verification (no API keys or network required)
- `references.md` — curated official documentation links and a Current (`>=1.0.0`) vs. Deprecated API migration note

## Learning Objectives

- Translate ambiguous product requirements into explicit, bounded `StateGraph` schemas, reducers, and routing contracts.
- Compose advanced orchestration patterns: `Send` map-reduce fan-out, `Command` state-and-route updates, nested subgraphs, and durable `interrupt()` approval loops.
- Separate ephemeral thread state (checkpointer), cross-session memory (`BaseStore`), and immutable runtime dependencies (`context_schema` + `Runtime`).
- Design deterministic, testable offline graphs with fake model responses, safe execution boundaries, idempotent side effects, and explicit loop/cost circuit breakers.
- Articulate production deployment decisions (Postgres checkpointing, retries, telemetry, prompt/schema versioning, and evaluation gates).

## Prerequisites

- Completion of core LangGraph topics: state schemas and reducers, conditional edges, persistence/checkpointers, human-in-the-loop interrupts, subgraphs, multi-agent coordination, and agentic RAG.
- Python 3.10+ with `typing` (`TypedDict`, `Annotated`, `Literal`), `dataclasses`, and basic software architecture fundamentals.
- For executing the runnable Python files locally: `pip install "langgraph>=1.0.0"` (all scripts run offline with zero API keys).

## Capstone Progression Architecture

```mermaid
flowchart LR
    subgraph Foundational["Foundational Single-Graph Systems"]
        P01["01 AI Research<br/>Assistant<br/>(Send + Verify)"]
        P02["02 Customer Support<br/>Agent<br/>(HITL + PII Guard)"]
        P04["04 Agentic RAG<br/>Chatbot<br/>(CRAG + Self-RAG)"]
    end

    subgraph MemoryAndDomain["Memory & Domain Pipelines"]
        P05["05 Personal AI<br/>Assistant<br/>(Store + MCP Mock)"]
        P06["06 Code Review<br/>Agent<br/>(AST + Patch Loop)"]
        P07["07 Data Analysis<br/>Agent<br/>(Safe Query Engine)"]
        P08["08 Document<br/>Processing Agent<br/>(IDP + Validation)"]
    end

    subgraph ComplexOrchestration["Multi-Agent & Autonomous Systems"]
        P03["03 Multi-Agent<br/>Research System<br/>(Supervisor + Subgraphs)"]
        P09["09 Travel Planning<br/>Agent<br/>(Constraints + Booking)"]
        P10["10 Autonomous Task<br/>Execution Agent<br/>(DAG + Replan + Budget)"]
    end

    P01 --> P03
    P02 --> P05
    P04 --> P08
    P05 --> P09
    P06 --> P10
    P07 --> P10
    P03 --> P10
```

## Navigation — All 10 Capstone Projects

| # | Project | Primary Architecture | Key LangGraph APIs | Difficulty |
| :---: | :--- | :--- | :--- | :---: |
| 01 | [01-ai-research-assistant](./01-ai-research-assistant/README.md) | Planner → `Send` Parallel Search → Deduplicate → Grounded Writer | `StateGraph`, `Send`, `operator.add`, `RetryPolicy`, `InMemorySaver` | Intermediate |
| 02 | [02-customer-support-agent](./02-customer-support-agent/README.md) | PII Redaction → Intent Router → Policy RAG → Refund HITL | `Command`, `interrupt()`, `context_schema`, `Runtime`, `InMemorySaver` | Intermediate |
| 03 | [03-multi-agent-research-system](./03-multi-agent-research-system/README.md) | Supervisor + Researcher / Analyst / Writer / Critic Subgraphs | Subgraphs, `Command`, `Send`, `operator.add`, `InMemorySaver` | Advanced |
| 04 | [04-agentic-rag-chatbot](./04-agentic-rag-chatbot/README.md) | Corrective & Self-Reflective RAG (Grade → Rewrite → Verify) | `StateGraph`, `Command`, conditional retry loops, `InMemorySaver` | Advanced |
| 05 | [05-personal-ai-assistant](./05-personal-ai-assistant/README.md) | Cross-Session Memory + MCP-Style Tool Orchestration + HITL | `InMemoryStore`, `Runtime`, `context_schema`, `interrupt()`, `Command` | Advanced |
| 06 | [06-code-review-agent](./06-code-review-agent/README.md) | Parallel Static/Security/Logic Review → Patch → Verify Loop | `Send`, `operator.add`, `interrupt()`, `Command`, bounded cycles | Advanced |
| 07 | [07-data-analysis-agent](./07-data-analysis-agent/README.md) | Schema Profiler → Validated Query Spec → Safe Execution → Insights | `StateGraph`, `Command`, `RetryPolicy`, `context_schema`, repair loop | Advanced |
| 08 | [08-document-processing-agent](./08-document-processing-agent/README.md) | OCR Quality Gate → Classify → `Send` Extract → Rule Check → HITL | `Send`, `operator.add`, `interrupt()`, `context_schema`, `Command` | Advanced |
| 09 | [09-travel-planning-agent](./09-travel-planning-agent/README.md) | Parallel Search → Budget/Schedule Solver → Re-plan → Booking HITL | `Send`, `InMemoryStore`, `interrupt()`, `Command`, `InMemorySaver` | Advanced |
| 10 | [10-autonomous-task-execution-agent](./10-autonomous-task-execution-agent/README.md) | DAG Plan → Guardrail Gate → Execute → Verify → Replan (Budgeted) | `Command`, `interrupt()`, `InMemoryStore`, `InMemorySaver`, `Runtime` | Production |

## Recommended Learning Sequence

1. **Start with bounded workflows & HITL:** `01-ai-research-assistant` → `02-customer-support-agent` → `04-agentic-rag-chatbot`.
2. **Add long-term memory & deterministic domain guardrails:** `05-personal-ai-assistant` → `07-data-analysis-agent` → `08-document-processing-agent`.
3. **Scale to parallel engineering & constraint solving:** `06-code-review-agent` → `09-travel-planning-agent`.
4. **Master hierarchical & autonomous orchestration:** `03-multi-agent-research-system` → `10-autonomous-task-execution-agent`.

## Outcomes

After completing this module, you will be able to:

- Architect and implement end-to-end stateful agent systems with predictable termination, explicit error handling, and replayable checkpoints.
- Enforce safety boundaries (PII redaction, allowlisted query specs, confidence thresholds, budget circuit breakers, and human approvals before irreversible actions).
- Explain and compare alternative orchestration topologies (linear pipelines, CRAG loops, supervisor subgraphs, and DAG plan-execute-replan engines) in architecture reviews and interviews.

## Navigation

- [Previous: 14-testing-and-observability](../14-testing-and-observability/README.md) • [Next: 16-practice-and-assessments](../16-practice-and-assessments/README.md)

## Official Documentation

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [Interrupts (HITL)](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [Multi-Agent Systems](https://docs.langchain.com/oss/python/langchain/multi-agent)
- [Agentic RAG](https://docs.langchain.com/oss/python/langgraph/agentic-rag)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
