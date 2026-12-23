# 10 — Workflow Design Patterns

> Part of [04 — Workflows & Control Flow](../README.md).

## Overview

Every control-flow primitive you learned in Topics 01–09 exists to compose reliable, maintainable production systems. The LangGraph **Workflows & Agents** guide organizes these into **five canonical workflow design patterns**—first choosing the simplest deterministic pattern that solves your problem, and stepping up to more dynamic architectures (or autonomous agents in later modules) only when needed.

The five blueprints:
1. **Prompt Chaining** (Sequential + optional gate)
2. **Routing** (Classifier → Specialist dispatch)
3. **Parallelization** (Sectioning & Voting)
4. **Orchestrator-Worker** (Dynamic planning + `Send` map-reduce)
5. **Evaluator-Optimizer** (Bounded generate → critique → refine cycle)

## Learning Objectives

- Recognize the exact problem profile best solved by each of the five canonical workflow patterns.
- Map each pattern directly to the LangGraph v1.0 primitives (`add_edge`, `add_conditional_edges`, reducers, `Send`, `Command`, cycles).
- Combine patterns cleanly (e.g., Orchestrator-Worker feeding into an Evaluator-Optimizer polishing loop).
- Apply a disciplined **"simplest-first" architecture decision checklist** before adding autonomy.
- Avoid over-engineering deterministic tasks into brittle autonomous agents.

## Prerequisites

- Completion of Topics [01](../01-sequential-workflows/README.md)–[09](../09-send-api-and-map-reduce/README.md).
- Solid grasp of reducers, `Send`, `Command`, subgraphs, and bounded cycles.
- `langgraph>=1.0.0` installed locally to execute the runnable script.

## Concepts Covered

- Workflows vs Autonomous Agents (spectrum of agency)
- **Prompt Chaining** (with quality gate)
- **Routing** (intent dispatch)
- **Parallelization** (sectioning & voting)
- **Orchestrator-Worker** (dynamic task breakdown via `Send`)
- **Evaluator-Optimizer** (bounded self-correction loop)
- Composing hybrid multi-pattern production graphs

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide covering all 5 blueprints, decision matrix, Mermaid diagrams, pitfalls, and interview Q&A |
| [code/01_workflow_design_patterns.py](./code/01_workflow_design_patterns.py) | Runnable offline zero-API-key showcase implementing and asserting all 5 canonical workflow patterns in one clean module |
| [references.md](./references.md) | Curated official LangGraph docs, API references, and v1.0 API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) including the **Pattern Selection Matrix** and **Hybrid Composition** architecture.
2. Run [code/01_workflow_design_patterns.py](./code/01_workflow_design_patterns.py) to compare all five blueprints side by side.
4. Advance to [05 — LLM Integration](../../05-llm-integration/README.md) to plug real chat models, structured outputs, and tool calling into these exact patterns.

## Running the Example

```bash
python code/01_workflow_design_patterns.py
```

Or from the repository root:

```bash
python 04-workflows-and-control-flow/10-workflow-design-patterns/code/01_workflow_design_patterns.py
```

## Exercises Overview & Expected Outcomes

Exercises ask you to select and justify the right pattern for realistic briefs (Beginner), combine two patterns into one hybrid graph (Intermediate), and build a full miniature report-generation architecture combining Routing → Orchestrator-Worker → Evaluator-Optimizer (Advanced).

## Official Documentation Links

- [Workflows and Agents Guide](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Graph API — Use Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Graph API — Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Using Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
