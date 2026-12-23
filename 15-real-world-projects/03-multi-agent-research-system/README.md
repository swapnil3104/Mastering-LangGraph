# 03 — Multi-Agent Research System

> Part of [15 — Real-World Projects](../README.md).

## Overview

A hierarchical **Multi-Agent Research System** featuring a **Supervisor** orchestrating four compiled specialist **subgraphs** — `researcher_subgraph` (with parallel `Send` fan-out), `analyst_subgraph` (cross-source synthesis & contradiction detection), `writer_subgraph` (executive draft creation), and `critic_subgraph` (rubric-based scoring and targeted revision feedback). All handoffs and routing transitions use explicit `Command(goto=..., update=...)` contracts and a shared handoff ledger.

## Learning Objectives

- Compose compiled LangGraph **subgraphs** inside a parent Supervisor graph with explicit state boundaries.
- Combine hierarchical supervision (`Command`) with intra-agent map-reduce parallelism (`Send`).
- Track cross-agent accountability using an append-only `handoff_log` reducer.
- Prevent infinite supervisor-critic ping-pong loops with explicit `revision_count` and `max_rounds` circuit breakers.

## Prerequisites

- Completion of `01-ai-research-assistant` or familiarity with `StateGraph`, `Send`, `Command`, subgraphs, and reducers.
- Python 3.10+ and `langgraph>=1.0.0` (only needed to execute the script; no API keys or network required).

## Concepts & Patterns Used

- **Supervisor Pattern:** Central router evaluates completed artifacts (`notes`, `analysis`, `draft`, `critic_score`) and dispatches the next specialist.
- **Compiled Subgraphs:** Each specialist owns focused internal steps (`plan_search` → `Send` workers → `curate_notes`, etc.) and exposes a clean I/O contract.
- **Evaluator Feedback Loop:** `critic_subgraph` scores accuracy, completeness, and structure; scores below `0.85` route back through `supervisor` to `writer_subgraph` with actionable critique.
- **Bounded Orchestration:** Explicit `step_count` and `revision_count` caps guarantee termination even when quality plateaus.

## Project Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Full architecture blueprint, Mermaid diagram, subgraph state isolation, production notes, and interview Q&A |
| [code/01_multi_agent_research_system.py](./code/01_multi_agent_research_system.py) | Offline-runnable supervisor + 4 specialist subgraphs capstone with `assert` checks |
| [references.md](./references.md) | Curated official LangGraph docs, multi-agent guides, and v1 migration notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) to compare shared-schema vs. isolated-schema subgraphs and understand supervisor routing invariants.
2. Trace [code/01_multi_agent_research_system.py](./code/01_multi_agent_research_system.py) from the four subgraph builders to the parent `supervisor` node.
3. Run the script locally and inspect the `handoff_log` showing the full multi-agent choreography.

## Run Command

```bash
pip install "langgraph>=1.0.0"
python 15-real-world-projects/03-multi-agent-research-system/code/01_multi_agent_research_system.py
```

## Expected Outcomes

- Executes `researcher` (parallel `Send` fan-out across 3 angles) → `analyst` (structured synthesis + trade-offs) → `writer` (initial draft) → `critic` (flags missing recommendation section, triggers revision) → `writer` (revised draft) → `critic` (passes rubric) → `finalize`.
- Verifies complete handoff ledger, revision recovery, and checkpoint history via assertions.

## Official Documentation

- [Multi-Agent Systems](https://docs.langchain.com/oss/python/langchain/multi-agent)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)
