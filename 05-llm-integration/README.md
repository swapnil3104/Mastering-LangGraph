# 🤖 05 — LLM Integration

> **Status:** ✅ Complete — Comprehensive notes, runnable offline-first Python examples, exercises, and curated references covering LangChain `>=1.0.0` & LangGraph `>=1.0.0`.

Connect **OpenAI, Google Gemini, Anthropic, Groq, and local Ollama** chat models cleanly inside LangGraph nodes—covering **LLM fundamentals**, **provider-agnostic initialization**, **prompt templates**, **structured outputs**, **model selection & routing**, **message handling**, **provider-specific integration guides**, and **resilient error handling**.

## 🎯 Overview

In LangGraph, nodes are plain Python functions that read state, perform work, and return partial state updates. Large Language Models (LLMs) are the reasoning engine invoked inside those nodes. Doing LLM integration well means keeping your graph logic decoupled from any single vendor, validating model outputs with strict schemas, managing message history and token budgets, streaming tokens cleanly, and gracefully surviving rate limits and transient failures.

## 🎓 Learning Objectives

By completing this module, you will be able to:

- Explain how chat models, tokens, context windows, sampling parameters, and stateless API calls behave inside stateful LangGraph workflows.
- Integrate any chat model provider using unified `init_chat_model()` initialization, streaming (`stream_mode="messages"`), and `usage_metadata` tracking.
- Build reusable, injection-safe `ChatPromptTemplate` pipelines with `MessagesPlaceholder` and dynamic state injection.
- Enforce reliable, typed outputs using `with_structured_output()` with Pydantic v2 models, `TypedDict`, and JSON schemas.
- Design cost-, latency-, and capability-aware model selection, tiered routing, and runtime `configurable_fields` switching.
- Manage multi-turn conversation state using `MessagesState`, `add_messages`, `trim_messages`, `RemoveMessage`, and summarization patterns.
- Configure and tune **OpenAI**, **Google Gemini**, and **Ollama (local)** chat models behind a common LangGraph node interface.
- Harden LLM nodes with `RetryPolicy`, `with_retry()`, `with_fallbacks()`, timeouts, structured-output repair, and circuit-breaker patterns.

## 📋 Prerequisites

- Python `3.10+` with familiarity in type hints, `TypedDict`, `dataclasses`, and Pydantic v2 (`BaseModel`).
- Completion of Modules 01–04, especially `StateGraph`, nodes, edges, conditional routing, and reducers from [04 — Workflows and Control Flow](../04-workflows-and-control-flow/README.md).
- Basic understanding of HTTP APIs, JSON, environment variables (`.env`), and rate limiting.
- *(Optional for live calls)* API keys for OpenAI (`OPENAI_API_KEY`) or Google Gemini (`GOOGLE_API_KEY`), or a local [Ollama](https://ollama.com/) installation. **All Python examples in this module run offline by default using deterministic fake/mock chat models.**

## 🗺️ Provider-Agnostic Integration Architecture

```mermaid
flowchart LR
    STATE["Graph State (MessagesState / TypedDict)"] --> PROMPT["ChatPromptTemplate + trim_messages"]
    CFG["RunnableConfig (model, temperature, tier)"] --> INIT["init_chat_model() / Model Factory"]
    INIT --> OAI["OpenAI (ChatOpenAI)"]
    INIT --> GEM["Google Gemini (ChatGoogleGenerativeAI)"]
    INIT --> OLL["Ollama (ChatOllama)"]
    PROMPT --> NODE["LangGraph LLM Node"]
    OAI --> NODE
    GEM --> NODE
    OLL --> NODE
    NODE --> SO["with_structured_output() / AIMessage"]
    NODE --> ERR["RetryPolicy + with_fallbacks()"]
    SO --> UPD["State Update (add_messages / typed field)"]
    ERR --> UPD
```

## 📚 Module Navigation

| # | Subtopic Folder | Focus Area | Runnable Example |
| :---: | :--- | :--- | :--- |
| 1 | [01-llm-fundamentals/](./01-llm-fundamentals/README.md) | Tokens, context windows, sampling params, stateless calls in stateful graphs, `usage_metadata` | [01_llm_fundamentals.py](./01-llm-fundamentals/code/01_llm_fundamentals.py) |
| 2 | [02-chat-model-integration/](./02-chat-model-integration/README.md) | `init_chat_model()`, `invoke`/`batch`/`stream`/`ainvoke`, `stream_mode="messages"`, node patterns | [01_chat_model_integration.py](./02-chat-model-integration/code/01_chat_model_integration.py) |
| 3 | [03-prompt-templates/](./03-prompt-templates/README.md) | `ChatPromptTemplate`, `MessagesPlaceholder`, few-shot prompts, partial variables, prompt injection safety | [01_prompt_templates.py](./03-prompt-templates/code/01_prompt_templates.py) |
| 4 | [04-structured-output/](./04-structured-output/README.md) | `with_structured_output()`, Pydantic v2, `json_schema` vs `function_calling` vs `json_mode`, `include_raw=True` | [01_structured_output.py](./04-structured-output/code/01_structured_output.py) |
| 5 | [05-model-selection/](./05-model-selection/README.md) | Capability vs cost vs latency, tiered routing, `configurable_fields`, runtime model switching | [01_model_selection.py](./05-model-selection/code/01_model_selection.py) |
| 6 | [06-message-handling/](./06-message-handling/README.md) | Message types, `MessagesState`, `add_messages`, `trim_messages`, `RemoveMessage`, summarization | [01_message_handling.py](./06-message-handling/code/01_message_handling.py) |
| 7 | [07-model-providers/](./07-model-providers/README.md) | Unified multi-provider abstraction + deep dives: [OpenAI](./07-model-providers/01-openai/README.md), [Google Gemini](./07-model-providers/02-google-gemini/README.md), [Ollama](./07-model-providers/03-ollama/README.md) | [01_model_providers.py](./07-model-providers/code/01_model_providers.py) |
| 8 | [08-error-handling/](./08-error-handling/README.md) | `RetryPolicy`, `with_retry()`, `with_fallbacks()`, timeouts, backoff, repair loops, circuit breakers | [01_error_handling.py](./08-error-handling/code/01_error_handling.py) |

### Nested Provider Guides (`07-model-providers/`)

| Provider | Folder | Integration Package | Example |
| :--- | :--- | :--- | :--- |
| OpenAI | [07-model-providers/01-openai/](./07-model-providers/01-openai/README.md) | `langchain-openai` | [01_openai.py](./07-model-providers/01-openai/code/01_openai.py) |
| Google Gemini | [07-model-providers/02-google-gemini/](./07-model-providers/02-google-gemini/README.md) | `langchain-google-genai` | [01_google_gemini.py](./07-model-providers/02-google-gemini/code/01_google_gemini.py) |
| Ollama (Local) | [07-model-providers/03-ollama/](./07-model-providers/03-ollama/README.md) | `langchain-ollama` | [01_ollama.py](./07-model-providers/03-ollama/code/01_ollama.py) |

## 🧭 Recommended Learning Sequence

1. **Foundations (`01` → `02`):** Understand how tokens, context windows, and generation parameters work, then wrap a chat model cleanly inside a LangGraph node with streaming and metadata capture.
2. **Inputs & Outputs (`03` → `04`):** Structure inputs with `ChatPromptTemplate` and constrain outputs with `with_structured_output()` before passing data to downstream routing nodes.
3. **Optimization & State (`05` → `06`):** Route requests to the right model tier and keep conversation history bounded inside `MessagesState`.
4. **Providers & Resilience (`07` → `08`):** Master provider-specific capabilities across OpenAI, Gemini, and Ollama, then protect production graphs with retries, fallbacks, and error boundaries.

## 🏆 Outcomes

After working through the notes, runnable scripts, and exercises, you will have reusable production patterns for:

- Provider-swappable LangGraph nodes tested deterministically offline.
- Type-safe routing and extraction pipelines backed by Pydantic v2 schemas.
- Token-budgeted, multi-turn chat graphs with clean message reducers.
- Fault-tolerant LLM orchestration with automatic retry, backoff, and fallback chains.

## 📖 Official Documentation & Links

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models)
- [LangChain Structured Output](https://docs.langchain.com/oss/python/langchain/structured-output)
- [LangChain Messages](https://docs.langchain.com/oss/python/langchain/messages)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

---

[← Previous: 04-workflows-and-control-flow](../04-workflows-and-control-flow/README.md) • [Next: 06-tools-and-tool-calling →](../06-tools-and-tool-calling/README.md)
