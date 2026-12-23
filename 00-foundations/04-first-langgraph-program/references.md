# References — First LangGraph Program

Curated official quickstart guides, API docs, and companion walkthroughs for `04-first-langgraph-program`.

## Official LangGraph Documentation (`langgraph>=1.0.0`)

- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart) — Official first-program guide.
- [LangGraph Python Overview](https://docs.langchain.com/oss/python/langgraph/overview) — High-level mental model and core capabilities.
- [Graph API Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api) — Detailed guide to `StateGraph`, nodes, edges, schemas, and reducers.
- [Using the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Practical how-to recipes for streaming, routing, and visualization.
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — Adding `InMemorySaver` and thread memory when ready.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Exact signatures for `StateGraph` and compiled graph methods.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code and runnable examples.
- [LangChain Academy](https://academy.langchain.com/) — Guided courses covering LangGraph fundamentals.

## Companion Repository Guide

- [Detailed Walkthrough in 02-environment-setup](../02-environment-setup/first-langgraph-program.md) — Extends this lesson with conditional routing, Mermaid/ASCII export, streaming, and a stateful LLM chatbot preview.

## Current (`langgraph>=1.0.0`) vs Deprecated APIs

| Use This (Current v1.0) | Avoid This (Deprecated / Legacy) | Notes |
| :--- | :--- | :--- |
| `from langgraph.graph import StateGraph, START, END, MessagesState` | `MessageGraph` | Standard graph builder and entry/exit sentinels |
| `StateGraph(State, input_schema=..., output_schema=..., context_schema=...)` | `config_schema` | Use `context_schema` for typed immutable runtime context |
| `from langgraph.checkpoint.memory import InMemorySaver` | Older `MemorySaver` alias (prefer `InMemorySaver`) | Current standard in-memory checkpointer |
| `from langchain.agents import create_agent` | `from langgraph.prebuilt import create_react_agent` | Use `create_agent` when stepping up to high-level prebuilt agents |
