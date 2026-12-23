# 14 — Testing & Observability

> **Status:** Complete — All 9 subtopic guides, references, and runnable offline examples are ready.

Make non-deterministic AI agents **reliable, debuggable, measurable, and safe** using **unit and integration testing**, **trajectory assertions**, **deterministic tool mocking**, **LangSmith tracing**, **time-travel debugging**, **automated evaluation**, **latency/token budget monitoring**, and **runtime security guardrails**.

## Module Overview

Traditional software tests assert exact outputs for fixed inputs. LangGraph workflows introduce branching state machines, checkpoint persistence, interrupts, tool calls, and stochastic LLM responses. This module builds a layered quality engineering practice tailored specifically to `langgraph>=1.0.0` applications:

1. **Fast offline verification** — isolate individual nodes, routers, reducers, and compiled graphs with `pytest`, `InMemorySaver`, and deterministic fake models.
2. **Agent-level & tool isolation** — assert full tool-call trajectories, state transitions, error recovery, and retry behavior without incurring API costs or network flakiness.
3. **Production observability & debugging** — instrument runs with `LANGSMITH_TRACING`, `@traceable` custom spans, `stream_mode="debug"`, and `get_state_history` time-travel replay.
4. **Continuous evaluation & governance** — score quality against curated datasets, track latency/token/cost budgets, and enforce prompt-injection, PII-redaction, and tool-allowlist guardrails.

## Learning Objectives

By completing this module, you will be able to:

- Write isolated, deterministic unit tests for LangGraph nodes, conditional routers, and custom state reducers.
- Test compiled `StateGraph` instances end-to-end with `InMemorySaver`, multi-turn `thread_id` state, and `interrupt` / `Command(resume=...)` flows.
- Verify multi-step agent trajectories, final states, and edge-case recovery paths using fake chat models.
- Mock `@tool` functions, external APIs, timeouts, and transient failures safely across sync and async test suites.
- Configure LangSmith tracing (`LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`) with `@traceable`, tags, and metadata.
- Debug failing runs with `stream_mode="debug"`, checkpoint inspection (`get_state` / `get_state_history`), and state-fork replay.
- Build deterministic, trajectory, and LLM-as-a-Judge evaluation harnesses backed by versioned datasets and regression gates.
- Instrument node-level latency, token usage, cost estimates, and SLA budget alerts using callbacks and structured metrics.
- Protect graphs with layered input/output guardrails covering prompt-injection detection, PII redaction, tool allowlists, and recursion limits.

## Prerequisites

- Familiarity with Python 3.11+, type hints, `TypedDict`, `pytest`, and async basics (`pytest-asyncio`).
- Understanding of LangGraph fundamentals: `StateGraph`, `START` / `END`, reducers (`add_messages`), conditional edges, `ToolNode`, `InMemorySaver`, and interrupts (`interrupt` / `Command`).
- Completion of earlier modules, especially [13 — LangGraph Deployment](../13-langgraph-deployment/README.md) for deployment context (optional for running offline examples).

## Testing & Observability Lifecycle

```mermaid
flowchart LR
    UT["01 Unit Testing\n(Nodes and Routers)"] --> IT["02 Integration Testing\n(StateGraph and Checkpoints)"]
    IT --> AT["03 Agent Testing\n(Trajectories and Loops)"]
    AT --> MT["04 Mocking Tools\n(Fakes and Fault Injection)"]
    MT --> LS["05 LangSmith Tracing\n(Spans, Tags, Metadata)"]
    LS --> DB["06 Debugging\n(Debug Stream and Time Travel)"]
    DB --> EV["07 Evaluation\n(Datasets and Evaluators)"]
    EV --> PM["08 Performance Monitoring\n(Latency and Token Budgets)"]
    PM --> SG["09 Security and Guardrails\n(PII, Injection, Allowlists)"]
    SG --> LS
```

## Module Contents

| # | Topic Folder | Focus Area | Key Artifacts |
| :---: | :--- | :--- | :--- |
| 01 | [01-unit-testing/](./01-unit-testing/) | Testing nodes, routers, reducers, and schemas in isolation | `README.md`, `notes.md`, `code/01_unit_testing.py`, `references.md` |
| 02 | [02-integration-testing/](./02-integration-testing/) | Full `StateGraph` tests with `InMemorySaver`, threads, and interrupts | `README.md`, `notes.md`, `code/01_integration_testing.py`, `references.md` |
| 03 | [03-agent-testing/](./03-agent-testing/) | Trajectory assertions, fake chat models, stop conditions, and state checks | `README.md`, `notes.md`, `code/01_agent_testing.py`, `references.md` |
| 04 | [04-mocking-tools/](./04-mocking-tools/) | Deterministic `@tool` fakes, fault injection, retries, and `ToolNode` tests | `README.md`, `notes.md`, `code/01_mocking_tools.py`, `references.md` |
| 05 | [05-langsmith-tracing/](./05-langsmith-tracing/) | `LANGSMITH_TRACING`, `@traceable`, run trees, tags, and metadata | `README.md`, `notes.md`, `code/01_langsmith_tracing.py`, `references.md` |
| 06 | [06-debugging/](./06-debugging/) | `stream_mode="debug"`, `get_state_history`, checkpoint replay, and forking | `README.md`, `notes.md`, `code/01_debugging.py`, `references.md` |
| 07 | [07-evaluation/](./07-evaluation/) | Curated datasets, deterministic/trajectory evaluators, and regression gates | `README.md`, `notes.md`, `code/01_evaluation.py`, `references.md` |
| 08 | [08-performance-monitoring/](./08-performance-monitoring/) | Node timing, token/cost accounting, p95 tracking, and budget enforcement | `README.md`, `notes.md`, `code/01_performance_monitoring.py`, `references.md` |
| 09 | [09-security-and-guardrails/](./09-security-and-guardrails/) | Prompt-injection screening, PII redaction, tool allowlists, and output checks | `README.md`, `notes.md`, `code/01_security_and_guardrails.py`, `references.md` |

## Recommended Learning Sequence

1. **Foundation (Lessons 01–02):** Build deterministic offline tests from single functions (`01-unit-testing`) up to compiled, checkpointed graphs (`02-integration-testing`).
2. **Agent Isolation (Lessons 03–04):** Verify multi-step reasoning loops (`03-agent-testing`) and replace flaky external integrations with controlled fakes (`04-mocking-tools`).
3. **Visibility & Diagnosis (Lessons 05–06):** Add structured tracing (`05-langsmith-tracing`) and master step-level debugging and time-travel inspection (`06-debugging`).
4. **Quality & Operations (Lessons 07–08):** Turn production traces into automated evaluation datasets (`07-evaluation`) and monitor latency, token, and cost budgets (`08-performance-monitoring`).
5. **Hardening (Lesson 09):** Enforce defensive guardrails around untrusted inputs, tool invocations, and generated outputs (`09-security-and-guardrails`).

## Expected Outcomes

After working through all 9 lessons and running their offline scripts, you will have:

- A reusable blueprint for zero-cost CI test suites covering nodes, edges, checkpoints, interrupts, and tool trajectories.
- Practical tracing, debugging, and time-travel inspection patterns ready for staging and production incidents.
- Quantitative evaluation and SLA monitoring templates to prevent silent quality or cost regressions.
- Defense-in-depth security wrappers that protect agentic graphs before production traffic arrives.

## Environment Setup

Install current `langgraph>=1.0.0` packages to execute the runnable examples locally (no API keys or network calls are required for any script in this module):

```bash
pip install "langgraph>=1.0.0" "langchain-core>=1.0.0" pytest pytest-asyncio
```

To verify individual scripts without external services:

```bash
python 14-testing-and-observability/01-unit-testing/code/01_unit_testing.py
```

## Official Documentation & Navigation

- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test)
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability)
- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangGraph Time Travel](https://docs.langchain.com/oss/python/langgraph/use-time-travel)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

---

[Previous: 13 — LangGraph Deployment](../13-langgraph-deployment/README.md) | [Next: 15 — Real-World Projects](../15-real-world-projects/README.md)
