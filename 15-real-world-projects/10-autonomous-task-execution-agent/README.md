# 10 — Autonomous Task Execution Agent

> Part of [15 — Real-World Projects](../README.md).

## Overview

The capstone **Autonomous Task Execution Agent** combines durable **DAG planning**, dependency-aware step scheduling, **risk-gated human approval (`interrupt()`)**, **budget/cost/step circuit breakers**, execution verification, **dynamic replanning** on failure via `Command`, and cross-session run archiving in `InMemoryStore`. It models how production autonomous agents stay **controllable, safe, and replayable** even when multi-step plans hit unexpected tool failures.

## Learning Objectives

- Model a multi-step task plan as a dependency-aware DAG inside `StateGraph`.
- Enforce hard operational circuit breakers (`max_steps`, `max_cost`, `max_replans`) via `context_schema` + `Runtime`.
- Gate irreversible or high-risk steps behind `interrupt()` before execution.
- Verify each step's post-condition and dynamically replan via fallback tasks when a primary step fails.
- Archive run outcomes and audit traces into `InMemoryStore` for observability and future learning.

## Prerequisites

- Familiarity with `StateGraph`, `Command`, `interrupt()`, `InMemorySaver`, `InMemoryStore`, and `context_schema` + `Runtime`.
- Python 3.10+ and `langgraph>=1.0.0` (only needed to run the script; no API keys or network required).

## Concepts & Patterns Used

- **Plan–Execute–Verify–Replan:** Full autonomous feedback loop driven by explicit DAG task states (`pending`, `done`, `failed`, `skipped`).
- **Safety Budget Meter:** Every executed step increments `steps_taken` and `cost_spent`; hitting limits exits cleanly to `summarize_run`.
- **Risk-Tiered Guardrail Gate:** Low/medium-risk steps auto-execute; `high`-risk/irreversible steps (like `deploy_release`) pause via `interrupt()`.
- **Dynamic Failure Recovery:** When a step fails verification (e.g., primary notification webhook down), `replan` injects a fallback task into the DAG while keeping completed tasks untouched.
- **Durable Checkpoint Replayability:** Full state snapshots allow inspecting every decision from `get_state_history()`.

## Project Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Full autonomous DAG blueprint, Mermaid diagram, safety/circuit-breaker notes, and interview Q&A |
| [code/01_autonomous_task_execution_agent.py](./code/01_autonomous_task_execution_agent.py) | Offline-runnable DAG plan-execute-verify-replan engine with HITL, budgets, and Store archive |
| [references.md](./references.md) | Curated official LangGraph docs and v1 migration notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) to study safety invariants, circuit breakers, and DAG replanning mechanics.
2. Trace [code/01_autonomous_task_execution_agent.py](./code/01_autonomous_task_execution_agent.py) step-by-step through primary failure → dynamic fallback injection → HITL release approval → completion archive.
3. Run the script locally and inspect the execution trace and checkpoint history length.

## Run Command

```bash
pip install "langgraph>=1.0.0"
python 15-real-world-projects/10-autonomous-task-execution-agent/code/01_autonomous_task_execution_agent.py
```

## Expected Outcomes

- Executes a 4-step release DAG (`run_checks` → `build_artifact` → `deploy_release` → `notify_team`).
- Pauses via `interrupt()` before the high-risk `deploy_release` step.
- Detects a simulated failure in `notify_team` (primary Slack webhook down), dynamically replans to inject `notify_email_fallback`, succeeds, archives the run summary in `InMemoryStore`, and passes all budget/checkpoint assertions.

## Official Documentation

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Interrupts (HITL)](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)
