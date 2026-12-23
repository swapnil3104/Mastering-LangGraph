# 03 — Ollama (Local Models)

> Part of [07 — Model Providers](../README.md) • [05 — LLM Integration](../../README.md).

## Overview

Ollama lets you run open-weights models (Llama, Qwen, Mistral, Gemma, DeepSeek, etc.) locally with **zero API key cost** and **zero external data egress**. Integrated via the standalone `langchain-ollama` package (`ChatOllama` / `init_chat_model("ollama:...")`), it is ideal for offline development, regulated PII workloads, air-gapped deployments, and cost-free LangGraph experimentation.

## Learning Objectives

- Initialize local models using `init_chat_model("ollama:<model>")` or `ChatOllama`.
- Tune local inference options: `base_url`, `num_ctx`, `keep_alive`, `temperature`, and `format="json"`.
- Understand hardware/RAM sizing, context-window defaults, and tool-calling nuances of smaller open-weights models.
- Gracefully handle local server unavailability (connection refused) inside LangGraph nodes.

## Prerequisites

- Completion of [07 — Model Providers](../README.md).
- *(Optional for live calls)* Local [Ollama](https://ollama.com/) installed (`ollama pull llama3.2`) and `pip install langchain-ollama`.

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section guide covering `ChatOllama`, `num_ctx`, `keep_alive`, privacy, and interview Q&A |
| [code/01_ollama.py](./code/01_ollama.py) | Offline-runnable LangGraph demonstrating local config, privacy-routing guard, and connection-error handling |
| [references.md](./references.md) | Official Ollama & LangChain references and Current vs Deprecated APIs |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md).
2. Run [code/01_ollama.py](./code/01_ollama.py).
3. Complete `exercises/` *(omitted in current layout)*, then advance to [08 — Error Handling](../../08-error-handling/README.md).

## Running the Example

```bash
# Offline by default (no running Ollama daemon needed)
python code/01_ollama.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Write an `estimate_vram_gb(params_b: float, quant_bits: int = 4) -> float` sizing helper for local model planning.
- **Intermediate:** Add a `check_ollama_health(base_url)` probe pattern that routes gracefully when the local daemon isn't running.
- **Advanced:** Compare structured-output prompt simplicity between a 3B local model and a frontier cloud model using a mock validator.

Outcome: You can run private, local, zero-API-cost LangGraph nodes confidently alongside cloud providers.

## Official Documentation

- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain Structured Output](https://docs.langchain.com/oss/python/langchain/structured-output)
