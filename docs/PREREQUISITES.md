# 🎓 Prerequisites for Mastering LangGraph

> A clear checklist of **Python, AI/LLM, data-structure, and tooling skills** to ensure a smooth journey from `00-foundations/` to production multi-agent systems.

---

## 📑 Table of Contents

1. [📊 Readiness Matrix](#-1-readiness-matrix)
2. [🐍 Python Essentials Checklist](#-2-python-essentials-checklist)
3. [🤖 LLM & AI Concepts Checklist](#-3-llm--ai-concepts-checklist)
4. [🛠️ Developer Tooling Checklist](#-4-developer-tooling-checklist)
5. [🧪 Quick Self-Assessment Test](#-5-quick-self-assessment-test)
6. [📚 Fast Catch-Up Resources](#-6-fast-catch-up-resources)

---

## 📊 1. Readiness Matrix

| Skill Area | Required Level | Needed Starting At | Nice-to-Have |
| :--- | :---: | :---: | :--- |
| **Python 3.11+ Core** | Intermediate | `00-foundations` | Generators, context managers |
| **Type Hints & Pydantic** | Basic–Int. | `02-state-management` | `Generic`, `Protocol`, validators |
| **Async Python (`async`/`await`)** | Basic | `04-workflows` / `13-deployment` | `asyncio.gather`, semaphores |
| **REST APIs & JSON** | Intermediate | `05-llm-integration` | Streaming SSE, retries, auth headers |
| **LLM Fundamentals** | Basic | `05-llm-integration` | Tokens, temperature, system prompts |
| **Tool / Function Calling** | Basic | `06-tools-and-tool-calling` | JSON Schema, MCP protocol |
| **Embeddings & Vector DBs** | Basic | `11-rag-with-langgraph` | Hybrid search, reranking |
| **Git, CLI & Docker** | Basic | `02` / `13-langgraph-deployment` | Compose, CI/CD, PostgreSQL |

---

## 🐍 2. Python Essentials Checklist

- [ ] Dictionaries, list comprehensions, functions, decorators (`@decorator`)
- [ ] Type annotations: `TypedDict`, `Annotated`, `Literal`, `Optional` / `X | None`
- [ ] Basic Pydantic `BaseModel` validation
- [ ] `async def` / `await` fundamentals for I/O-bound calls
- [ ] Virtual environments (`.venv`, `uv`, or `pip`) and `.env` loading

```python
# If this snippet makes sense, you are 100% ready!
import operator
from typing import Annotated, TypedDict, Literal

class ExampleState(TypedDict):
    query: str
    logs: Annotated[list[str], operator.add]

def route(state: ExampleState) -> Literal["fast", "deep"]:
    return "fast" if len(state["query"]) < 50 else "deep"
```

---

## 🤖 3. LLM & AI Concepts Checklist

- [ ] Difference between system, user, assistant, and tool messages
- [ ] Context windows, tokens, and input/output pricing
- [ ] Structured JSON output & tool calling basics
- [ ] Basic RAG flow (chunk → embed → retrieve → generate)

---

## 🛠️ 4. Developer Tooling Checklist

- [ ] Python `>= 3.11` installed (`3.12` recommended)
- [ ] Git installed and configured
- [ ] Code editor (VS Code / Cursor) with Python + Pylance extensions
- [ ] Optional: API key from OpenAI / Anthropic / Google Gemini — **or** local Ollama for zero cost

---

## 🧪 5. Quick Self-Assessment Test

| Question | Readiness Signal |
| :--- | :--- |
| Can you explain why `dict.copy()` differs from mutating a dict in place? | Crucial for clean node updates |
| Can you explain what a **cycle** in a directed graph is? | Core to LangGraph loops |
| Can you load an API key from `.env` without hardcoding it? | Required for safe demos |
| Can you write a basic `pytest` assertion? | Ready for Module `14` & `tests/` |

---

## 📚 6. Fast Catch-Up Resources

- **Python Docs — Typing:** https://docs.python.org/3/library/typing.html
- **Pydantic v2 Docs:** https://docs.pydantic.dev
- **uv Quickstart:** https://docs.astral.sh/uv/
- **Companion Guide:** [INSTALLATION.md](./INSTALLATION.md)
