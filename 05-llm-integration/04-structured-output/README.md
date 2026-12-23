# 04 — Structured Output

> Part of [05 — LLM Integration](../README.md).

## Overview

Downstream LangGraph nodes, conditional routers, databases, and APIs need **typed, validated data**—not free-form paragraphs wrapped in markdown fences. LangChain's `model.with_structured_output(Schema)` enforces Pydantic v2, `TypedDict`, or JSON Schema outputs natively so your graph edges can branch with confidence.

## Learning Objectives

- Define strict output schemas with Pydantic v2 (`BaseModel`, `Field`, `Literal`, `Optional`).
- Use `model.with_structured_output(Schema)` inside LangGraph extraction and routing nodes.
- Compare `method="json_schema"` (strict native schema), `method="function_calling"`, and `method="json_mode"`.
- Capture both parsed objects AND raw `AIMessage` token metadata using `include_raw=True`.
- Handle `parsing_error` safely without crashing the graph.

## Prerequisites

- Completion of [02 — Chat Model Integration](../02-chat-model-integration/README.md) and [03 — Prompt Templates](../03-prompt-templates/README.md).
- Familiarity with Pydantic v2 (`BaseModel`, `Field`).

## Concepts Covered

- Native `with_structured_output(schema, method=..., include_raw=...)`.
- Pydantic v2 vs `TypedDict` vs raw JSON Schema dict.
- Routing LangGraph conditional edges directly off validated `Literal` fields.
- Extracting `usage_metadata` and detecting validation errors when `include_raw=True`.
- Schema design tips (clear `Field(description=...)`, small enums, avoiding deeply nested unions).

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section guide covering schema strategies, Mermaid routing flow, and interview Q&A |
| [code/01_structured_output.py](./code/01_structured_output.py) | Offline-runnable LangGraph triage router using Pydantic v2 + `with_structured_output(..., include_raw=True)` |
| [references.md](./references.md) | Official structured-output docs and Current vs Deprecated API table |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md), especially the comparison of `json_schema` vs `function_calling` vs `json_mode`.
2. Run [code/01_structured_output.py](./code/01_structured_output.py).
4. Advance to [05 — Model Selection](../05-model-selection/README.md).

## Running the Example

```bash
# Optional: install dependencies to execute live against LangGraph
pip install "langgraph>=1.0.0" "langchain>=1.0.0" "langchain-core>=1.0.0" "pydantic>=2.0.0"

# Runs offline with a deterministic fake chat model supporting with_structured_output
python code/01_structured_output.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Define a Pydantic v2 `InvoiceExtraction` model with validators and field descriptions.
- **Intermediate:** Wire `with_structured_output(..., include_raw=True)` into a LangGraph node that records token usage and branches on a `parsing_error` fallback edge.
- **Advanced:** Build a self-correcting extraction loop (bounded to 2 retries) that feeds Pydantic `ValidationError` messages back to the model.

Outcome: Your LangGraph routers and extractors consume guaranteed, validated schemas instead of fragile regex/JSON scraping.

## Official Documentation

- [LangChain Structured Output](https://docs.langchain.com/oss/python/langchain/structured-output)
- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
