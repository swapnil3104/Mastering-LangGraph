# 01 — OpenAI

> Part of [07 — Model Providers](../README.md) • [05 — LLM Integration](../../README.md).

## Overview

OpenAI models are widely used in LangGraph workflows for reliable tool calling, strict JSON-schema structured outputs, prompt caching, and reasoning models. This guide covers configuring `ChatOpenAI` (via `langchain-openai` or `init_chat_model("openai:...")`), tuning standard vs reasoning parameters, capturing token-cache metrics, and testing offline.

## Learning Objectives

- Initialize OpenAI chat models using `init_chat_model("openai:<model>")` and `ChatOpenAI`.
- Configure `method="json_schema", strict=True` for guaranteed structured outputs.
- Track cached input tokens and reasoning tokens via `usage_metadata`.
- Tune `timeout`, `max_retries`, `temperature`, and `max_completion_tokens` appropriately for standard vs reasoning models.

## Prerequisites

- Completion of [07 — Model Providers](../README.md) and [04 — Structured Output](../../04-structured-output/README.md).
- *(Optional for live calls)* `OPENAI_API_KEY` and `pip install langchain-openai`.

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section guide covering `ChatOpenAI`, strict JSON schema, prompt caching, and interview Q&A |
| [code/01_openai.py](./code/01_openai.py) | Offline-runnable LangGraph demonstrating OpenAI config, `usage_metadata` cache metrics, and strict-schema routing |
| [references.md](./references.md) | Official OpenAI & LangChain references and Current vs Deprecated APIs |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md).
2. Run [code/01_openai.py](./code/01_openai.py).
3. Complete `exercises/` *(omitted in current layout)*, then continue to [02 — Google Gemini](../02-google-gemini/README.md).

## Running the Example

```bash
# Offline by default (no OPENAI_API_KEY needed)
python code/01_openai.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Build a validated OpenAI client factory checking `OPENAI_API_KEY` without logging the secret.
- **Intermediate:** Extract `input_token_details["cache_read"]` and compute effective prompt-caching savings.
- **Advanced:** Add a model-family parameter guard preventing invalid `temperature` kwargs on reasoning-series models.

Outcome: You can integrate OpenAI cleanly, safely, and cost-efficiently in production LangGraph nodes.

## Official Documentation

- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models)
- [LangChain Structured Output](https://docs.langchain.com/oss/python/langchain/structured-output)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
