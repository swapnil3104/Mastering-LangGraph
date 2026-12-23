# 01 — LLM Fundamentals

> Part of [05 — LLM Integration](../README.md).

## Overview

Before wiring API keys, prompt templates, or fallback chains into a LangGraph workflow, you need a sharp mental model of **what a Large Language Model actually does at runtime**. This lesson explains tokenization, context windows, sampling controls, latency/cost economics, and how stateless LLM calls combine with stateful LangGraph execution.

## Learning Objectives

- Distinguish legacy text-completion LLMs from modern instruction-tuned chat models.
- Understand how tokenization affects prompt length, pricing, latency, and formatting artifacts.
- Configure `temperature`, `top_p`, `max_tokens`, and `stop` sequences intentionally per graph node.
- Track token usage (`usage_metadata`) and model metadata (`response_metadata`) inside LangGraph state.
- Recognize why LLMs are stateless per call and how LangGraph provides durable memory and orchestration.

## Prerequisites

- Completion of [04 — Workflows and Control Flow](../../04-workflows-and-control-flow/README.md) (`StateGraph`, nodes, reducers).
- Python `3.10+` with `TypedDict` and basic `operator.add` reducer knowledge.

## Concepts Covered

- Autoregressive next-token prediction and stop conditions (`finish_reason`).
- Subword tokenization (BPE / SentencePiece) and the input vs output token cost asymmetry.
- Context window budgeting (system prompt + history + retrieved context + output reserve).
- Sampling parameters: `temperature`, `top_p`, `max_tokens`, `seed`, penalties.
- `AIMessage.usage_metadata` and `AIMessage.response_metadata`.
- Stateless inference vs stateful LangGraph nodes.

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Detailed 19-section technical notes with Mermaid flow diagram and interview Q&A |
| [code/01_llm_fundamentals.py](./code/01_llm_fundamentals.py) | Offline-runnable LangGraph example inspecting tokens, sampling config, and cumulative `usage_metadata` |
| [references.md](./references.md) | Official docs and current (`>=1.0.0`) vs deprecated API guide |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) from **Introduction** through **Architecture & Execution Flow**.
2. Inspect and run [code/01_llm_fundamentals.py](./code/01_llm_fundamentals.py).
4. Review [references.md](./references.md) before moving to [02 — Chat Model Integration](../02-chat-model-integration/README.md).

## Running the Example

```bash
# Optional: install dependencies to execute live against LangGraph
pip install "langgraph>=1.0.0" "langchain>=1.0.0" "langchain-core>=1.0.0"

# Runs offline with a deterministic fake chat model by default
python code/01_llm_fundamentals.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Build a token estimator and inspect context window utilization across prompts.
- **Intermediate:** Compare deterministic (`temperature=0.0`) vs creative (`temperature=0.8`) node configs in one graph.
- **Advanced:** Add a context-budget guard node that trims or rejects oversized inputs before calling the model.

Outcome: You can accurately budget tokens, tune sampling parameters per node role, and capture auditable usage metrics in every LLM call.

## Official Documentation

- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models)
- [LangChain Messages](https://docs.langchain.com/oss/python/langchain/messages)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
