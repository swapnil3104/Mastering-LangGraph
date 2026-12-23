# 08 — Agent Reflection

> Part of [07 — Building AI Agents](../README.md).

## Overview

Even strong LLMs frequently miss constraints, edge cases, or clarity issues on their first draft. **Agent Reflection** (also called **Evaluator-Optimizer** or **Generator ↔ Critic**) adds an explicit **review-and-revise loop** so drafts are evaluated against concrete rubrics or deterministic checks before returning to the user.

## Learning Objectives

- Implement a **Generator ↔ Critic** refinement loop in LangGraph using `StateGraph` and `Command`.
- Combine **deterministic rubric checks** (length, citations, forbidden terms, syntax) with LLM critique.
- Enforce **convergence guards** (`max_revisions`, score plateau detection) and return the *best* draft seen.
- Recognize when reflection genuinely improves quality vs. when it wastes tokens (echo-chamber self-praise).

## Prerequisites

- [04 — Custom Agent](../04-custom-agent/README.md)
- [05 — Agent Loops](../05-agent-loops/README.md)
- Python 3.10+ and `langgraph>=1.0.0`

## Concepts Covered

- Evaluator-Optimizer workflow (Anthropic taxonomy)
- Deterministic vs. LLM-as-a-Judge critics
- Best-draft tracking across revisions
- Stopping criteria: threshold passed, `max_revisions`, score regression/plateau

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section guide to reflection loops, rubrics, best-draft tracking, and interview Q&A |
| [code/01_agent_reflection.py](./code/01_agent_reflection.py) | Offline Generator ↔ Critic loop refining a release note until all rubric checks pass |
| [references.md](./references.md) | Official LangGraph docs and Anthropic Evaluator-Optimizer guide |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) sections 1–7 to see why external grounding beats pure self-critique.
2. Run [code/01_agent_reflection.py](./code/01_agent_reflection.py) and inspect the draft/critique/revision history.

## Running the Example

```bash
python code/01_agent_reflection.py
```

*(Requires `langgraph>=1.0.0`. Runs completely offline with zero API keys.)*

## Exercises Overview & Expected Outcomes

- **Beginner:** Add a new rubric check requiring at least one concrete metric or version number.
- **Intermediate:** Track `best_draft` and `best_score` so if revision 3 scores *lower* than revision 2, revision 2 is returned.
- **Advanced:** Add a plateau detector that exits early when two consecutive revisions produce identical scores.

## Official Documentation

- [LangGraph Workflows & Agents (Evaluator-Optimizer)](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
