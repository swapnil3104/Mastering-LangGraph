# 07 — Model Providers

> Part of [05 — LLM Integration](../README.md).

## Overview

Production LangGraph systems rarely stay locked to a single LLM vendor forever. This lesson covers the **provider-agnostic architecture** for integrating **OpenAI**, **Google Gemini**, and **local Ollama** models behind a single `init_chat_model()` adapter layer, comparing their strengths, quirks, packages, environment variables, and structured-output/tool-calling behaviors.

## Provider Deep-Dive Guides

| Provider | Folder | Integration Package | Env Variable / Runtime |
| :--- | :--- | :--- | :--- |
| **OpenAI** | [01-openai/](./01-openai/README.md) | `langchain-openai` | `OPENAI_API_KEY` |
| **Google Gemini** | [02-google-gemini/](./02-google-gemini/README.md) | `langchain-google-genai` | `GOOGLE_API_KEY` |
| **Ollama (Local)** | [03-ollama/](./03-ollama/README.md) | `langchain-ollama` | Local Ollama server (`http://localhost:11434`) |

## Learning Objectives

- Isolate vendor imports and provider-specific kwargs inside a thin factory module.
- Compare OpenAI, Google Gemini, and Ollama across structured outputs, tool calling, context length, latency, and privacy.
- Switch providers at runtime via `init_chat_model("provider:model")` or `model_provider` config.
- Handle subtle cross-provider differences (`usage_metadata`, message ordering, rate limits, streaming usage).

## Prerequisites

- Completion of [02 — Chat Model Integration](../02-chat-model-integration/README.md) and [05 — Model Selection](../05-model-selection/README.md).

## Concepts Covered

- Unified adapter pattern (`init_chat_model()` + `BaseChatModel`).
- Provider package isolation & optional dependency imports.
- Cross-provider capability matrix (strict JSON schema, streaming, vision, local privacy).
- Portability pitfalls (empty message content, consecutive roles, reasoning-model params).

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section multi-provider guide with comparison matrix, Mermaid adapter diagram, and interview Q&A |
| [code/01_model_providers.py](./code/01_model_providers.py) | Offline-runnable multi-provider adapter running the same LangGraph across mocked OpenAI, Gemini, and Ollama backends |
| [references.md](./references.md) | Official provider integration docs and Current vs Deprecated API table |
| [01-openai/](./01-openai/README.md) | Deep dive: OpenAI (`ChatOpenAI`, strict JSON schema, reasoning models, caching) |
| [02-google-gemini/](./02-google-gemini/README.md) | Deep dive: Google Gemini (`ChatGoogleGenerativeAI`, long context, multimodality, safety settings) |
| [03-ollama/](./03-ollama/README.md) | Deep dive: Ollama (`ChatOllama`, local privacy, model tags, GPU/RAM tuning, zero API cost) |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) for the cross-provider comparison and adapter pattern.
2. Run [code/01_model_providers.py](./code/01_model_providers.py).
3. Explore each provider subfolder: [01-openai/](./01-openai/README.md), [02-google-gemini/](./02-google-gemini/README.md), and [03-ollama/](./03-ollama/README.md).
4. Complete the exercises in `exercises/` *(omitted in current layout)*, then advance to [08 — Error Handling](../08-error-handling/README.md).

## Running the Example

```bash
# Runs offline with deterministic simulated OpenAI, Gemini, and Ollama adapters
python code/01_model_providers.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Write a provider health-check helper verifying environment variables and package availability without exposing secrets.
- **Intermediate:** Build a cross-provider fallback chain (`openai` → `google_genai` → `ollama`) inside one LangGraph adapter.
- **Advanced:** Add a provider-compatibility test suite asserting identical state schema outputs across all three simulated backends.

Outcome: You can switch or combine OpenAI, Gemini, and Ollama cleanly without leaking vendor assumptions into your LangGraph nodes.

## Official Documentation

- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models)
- [LangChain Structured Output](https://docs.langchain.com/oss/python/langchain/structured-output)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
