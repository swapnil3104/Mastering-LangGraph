# 03 — Prompt Templates

> Part of [05 — LLM Integration](../README.md).

## Overview

In production LangGraph systems, prompts are structured interfaces between application state and model reasoning—not messy f-strings scattered across nodes. This lesson covers `ChatPromptTemplate`, `MessagesPlaceholder`, partial variables, few-shot prompting, dynamic runtime injection, and defense against prompt injection.

## Learning Objectives

- Construct multi-role prompts using `ChatPromptTemplate.from_messages()`.
- Inject dynamic conversation history cleanly via `MessagesPlaceholder`.
- Pre-bind static variables with `.partial()` and compose reusable templates across nodes.
- Format few-shot examples with `FewShotChatMessagePromptTemplate`.
- Prevent brace-escaping bugs and prompt-injection risks when embedding untrusted user input or JSON.

## Prerequisites

- Completion of [01 — LLM Fundamentals](../01-llm-fundamentals/README.md) and [02 — Chat Model Integration](../02-chat-model-integration/README.md).
- Basic understanding of `MessagesState` and role-tagged messages.

## Concepts Covered

- `ChatPromptTemplate` vs raw Python f-strings.
- `MessagesPlaceholder(variable_name="history", optional=True)`.
- Partial formatting (`.partial(policy="...")`) and template variables.
- Escaping literal `{` and `}` characters (`{{` / `}}`) and preventing template injection.
- Dynamic system-prompt construction inside LangGraph nodes from state/config.
- Prompt versioning & separation of instructions from untrusted data.

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section technical guide with Mermaid diagram, security tips, and interview Q&A |
| [code/01_prompt_templates.py](./code/01_prompt_templates.py) | Offline-runnable LangGraph using `ChatPromptTemplate`, `MessagesPlaceholder`, `.partial()`, and few-shot examples |
| [references.md](./references.md) | Curated official docs and Current vs Deprecated API guide |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md), focusing on `MessagesPlaceholder` and prompt-injection safety.
2. Run [code/01_prompt_templates.py](./code/01_prompt_templates.py).
4. Continue to [04 — Structured Output](../04-structured-output/README.md).

## Running the Example

```bash
# Optional: install dependencies to execute live against LangGraph
pip install "langgraph>=1.0.0" "langchain>=1.0.0" "langchain-core>=1.0.0"

# Runs offline with a deterministic fake chat model by default
python code/01_prompt_templates.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Convert raw f-string prompts into a validated `ChatPromptTemplate` with `.partial()` defaults.
- **Intermediate:** Add `FewShotChatMessagePromptTemplate` to classify support tickets inside a LangGraph node.
- **Advanced:** Build a prompt-hardening node that safely handles literal braces (`{json}`) and wraps untrusted user text in XML delimiters.

Outcome: You can build maintainable, testable, injection-resistant prompt pipelines inside any LangGraph workflow.

## Official Documentation

- [LangChain Messages](https://docs.langchain.com/oss/python/langchain/messages)
- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
