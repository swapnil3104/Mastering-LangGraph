# 05 — Model Selection

> Part of [05 — LLM Integration](../README.md).

## Overview

Using the largest frontier model for every node in a LangGraph workflow wastes money and adds unnecessary latency. **Model selection** is the engineering discipline of matching each node—classification, extraction, synthesis, deep reasoning, or private local processing—to the right model tier, and switching models dynamically at runtime via `RunnableConfig` and `configurable_fields`.

## Learning Objectives

- Evaluate models along four axes: capability, latency (TTFT & tokens/sec), cost, and privacy/deployment constraints.
- Design tiered routing graphs (fast/cheap model for triage, reasoning/frontier model for hard queries).
- Enable runtime model switching with `init_chat_model(..., configurable_fields=...)`.
- Pass tenant/plan overrides safely through `config={"configurable": {"model_tier": ...}}`.
- Estimate cost savings between single-model and tiered-model graph architectures.

## Prerequisites

- Completion of [01 — LLM Fundamentals](../01-llm-fundamentals/README.md) through [04 — Structured Output](../04-structured-output/README.md).
- Familiarity with conditional edges and `RunnableConfig`.

## Concepts Covered

- Fast/mini vs balanced vs reasoning/frontier vs local/open-weights model tiers.
- Capability requirements: structured outputs, tool calling, vision/multimodality, long context.
- Runtime switching with `configurable_fields=("model", "model_provider", "temperature")`.
- Cascading / escalation routing (try cheap model first; escalate only when needed).
- Cost-per-task modeling (input/output tokens × retry rate).

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section guide with model-selection matrix, Mermaid tiered router, and interview Q&A |
| [code/01_model_selection.py](./code/01_model_selection.py) | Offline-runnable LangGraph implementing tiered routing, `RunnableConfig` overrides, and cost accounting |
| [references.md](./references.md) | Official docs and Current vs Deprecated API table |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) and review the decision matrix.
2. Run [code/01_model_selection.py](./code/01_model_selection.py) to compare tiered vs frontier-only costs.
4. Move on to [06 — Message Handling](../06-message-handling/README.md).

## Running the Example

```bash
# Optional: install dependencies to execute live against LangGraph
pip install "langgraph>=1.0.0" "langchain>=1.0.0" "langchain-core>=1.0.0"

# Runs offline with deterministic tiered mock chat models by default
python code/01_model_selection.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Build a declarative `MODEL_REGISTRY` mapping logical tiers (`"fast"`, `"balanced"`, `"reasoning"`, `"local"`) to model specs and pricing.
- **Intermediate:** Add `config["configurable"]["force_tier"]` override support with allowlist validation (reject unknown model strings!).
- **Advanced:** Implement a confidence-based cascade: run `"fast"` first, escalate to `"reasoning"` only when confidence `< 0.75`, and compute aggregate savings over a 10-query batch.

Outcome: You can architect multi-model LangGraph workflows that cut cost and latency without sacrificing accuracy on hard tasks.

## Official Documentation

- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangChain Academy](https://academy.langchain.com/)
