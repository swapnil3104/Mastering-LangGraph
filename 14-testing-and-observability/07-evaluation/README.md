# 07 — Evaluation

> Part of [14 — Testing & Observability](../README.md).

## Overview

Unit and integration tests verify code mechanics, but **evaluation** measures whether an AI system actually produces *good* answers, picks the *right* tools, stays grounded in context, and improves over time. By pairing versioned **datasets** with **deterministic, trajectory, and LLM-as-a-Judge evaluators**, you turn subjective prompt tweaking into measurable, repeatable CI/CD regression gates.

## Learning Objectives

- Structure curated evaluation datasets with inputs, reference routes, expected tool trajectories, and required facts.
- Implement deterministic evaluators (exact match, keyword coverage, schema checks) and trajectory evaluators.
- Understand when to pair fast deterministic checks with LLM-as-a-Judge rubric scoring and pairwise comparisons.
- Aggregate run scores and enforce automated minimum-threshold regression gates before merging changes.
- Map local offline evaluation harnesses onto LangSmith datasets and experiments.

## Prerequisites

- Completion of [03 — Agent Testing](../03-agent-testing/README.md) and [05 — LangSmith Tracing](../05-langsmith-tracing/README.md).
- Basic familiarity with precision/recall concepts and rubric design.

## Concepts Covered

- Offline evaluation vs. online production evaluation
- Golden dataset curation from real traces and failure modes
- Final-response vs. single-step vs. trajectory evaluation
- Deterministic, statistical, and LLM-as-a-Judge evaluators
- Judge bias mitigation (rubric grounding, reference answers, order randomization)
- Experiment tracking and CI regression thresholds

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Detailed 19-section guide covering datasets, evaluators, judges, and regression gates |
| [code/01_evaluation.py](./code/01_evaluation.py) | Runnable offline evaluation harness with route, trajectory, and keyword-coverage gates |
| [references.md](./references.md) | Official LangSmith evaluation/home docs and Current vs Deprecated API notes |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) to select the right evaluator mix for your application.
2. Execute [code/01_evaluation.py](./code/01_evaluation.py) and experiment with lowering or raising a threshold gate.
3. Read [references.md](./references.md) to connect local evaluation patterns to LangSmith experiments.

## Running the Example

```bash
python 14-testing-and-observability/07-evaluation/code/01_evaluation.py
```

## Expected Outcomes

- You can quantify prompt, model, and graph changes reliably against versioned datasets and block regressions automatically.

## Official Documentation

- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability)
- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test)
- [LangChain Academy](https://academy.langchain.com/)
