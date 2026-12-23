# 02 — Google Gemini

> Part of [07 — Model Providers](../README.md) • [05 — LLM Integration](../../README.md).

## Overview

Google Gemini models (integrated via `langchain-google-genai` and `init_chat_model("google_genai:...")`) excel at **very large context windows**, **native multimodal inputs** (images, PDFs, audio, video), fast low-cost `Flash` tiers, and native structured outputs. This guide covers configuration, safety settings, multimodal content blocks, and offline testing inside LangGraph.

## Learning Objectives

- Initialize Gemini chat models via `init_chat_model("google_genai:<model>")` or `ChatGoogleGenerativeAI`.
- Structure multimodal `HumanMessage` content blocks (text + image/document references).
- Handle Gemini-specific options cleanly (e.g., `GOOGLE_API_KEY`, safety settings, finish reasons like `SAFETY`).
- Read normalized `usage_metadata` and test Gemini graphs offline.

## Prerequisites

- Completion of [07 — Model Providers](../README.md).
- *(Optional for live calls)* `GOOGLE_API_KEY` and `pip install langchain-google-genai`.

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section guide covering `ChatGoogleGenerativeAI`, long context, multimodality, and interview Q&A |
| [code/01_google_gemini.py](./code/01_google_gemini.py) | Offline-runnable LangGraph demonstrating multimodal content blocks, safety finish handling, and normalized usage |
| [references.md](./references.md) | Official Gemini & LangChain docs and Current vs Deprecated APIs |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md).
2. Run [code/01_google_gemini.py](./code/01_google_gemini.py).
3. Complete `exercises/` *(omitted in current layout)*, then continue to [03 — Ollama](../03-ollama/README.md).

## Running the Example

```bash
# Offline by default (no GOOGLE_API_KEY needed)
python code/01_google_gemini.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Build a multimodal `HumanMessage` helper combining text instructions with an image URL or base64 data block.
- **Intermediate:** Handle a Gemini safety-block `finish_reason` cleanly inside a LangGraph conditional edge.
- **Advanced:** Compare RAG chunking vs full-document long-context prompting cost on a simulated 200k-token corpus.

Outcome: You can harness Gemini's long context, speed, and multimodality reliably inside LangGraph workflows.

## Official Documentation

- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models)
- [LangChain Messages](https://docs.langchain.com/oss/python/langchain/messages)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
