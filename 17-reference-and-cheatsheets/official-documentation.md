# Official Documentation & Curated Resources

Verified official documentation, API references, tutorials, repositories, and learning pathways for `langgraph >= 1.0.0` and `langchain >= 1.0.0`.

---

## 1. Core LangGraph Documentation

| Topic | Official URL |
| :--- | :--- |
| LangGraph Python Overview | https://docs.langchain.com/oss/python/langgraph/overview |
| Quickstart | https://docs.langchain.com/oss/python/langgraph/quickstart |
| Thinking in LangGraph | https://docs.langchain.com/oss/python/langgraph/thinking-in-langgraph |
| Workflows & Agents Guide | https://docs.langchain.com/oss/python/langgraph/workflows-agents |
| Graph API Concepts | https://docs.langchain.com/oss/python/langgraph/graph-api |
| Use the Graph API (How-To) | https://docs.langchain.com/oss/python/langgraph/use-graph-api |
| Persistence (Checkpointers & Stores) | https://docs.langchain.com/oss/python/langgraph/persistence |
| Add Memory | https://docs.langchain.com/oss/python/langgraph/add-memory |
| Human-in-the-Loop & Interrupts | https://docs.langchain.com/oss/python/langgraph/interrupts |
| Streaming | https://docs.langchain.com/oss/python/langgraph/streaming |
| Subgraphs | https://docs.langchain.com/oss/python/langgraph/use-subgraphs |
| Durable Execution | https://docs.langchain.com/oss/python/langgraph/durable-execution |
| Time Travel | https://docs.langchain.com/oss/python/langgraph/use-time-travel |
| Testing LangGraph Apps | https://docs.langchain.com/oss/python/langgraph/test |
| LangGraph v1 Release & Migration | https://docs.langchain.com/oss/python/releases/langgraph-v1 |

---

## 2. LangChain, Multi-Agent, MCP & LangSmith Docs

| Topic | Official URL |
| :--- | :--- |
| LangChain / LangGraph Docs Portal | https://docs.langchain.com |
| High-Level Agents (`create_agent`) | https://docs.langchain.com/oss/python/langchain/agents |
| Multi-Agent Systems | https://docs.langchain.com/oss/python/langchain/multi-agent |
| Model Context Protocol (MCP) | https://docs.langchain.com/oss/python/langchain/mcp |
| LangSmith Observability & Tracing | https://docs.langchain.com/oss/python/langsmith/observability |
| LangSmith Home | https://docs.langchain.com/langsmith/home |
| LangGraph Python API Reference | https://reference.langchain.com/python/langgraph/ |

---

## 3. Source Code, Packages & Structured Courses

- **LangGraph GitHub Repository:** https://github.com/langchain-ai/langgraph
- **LangGraph on PyPI:** https://pypi.org/project/langgraph/
- **LangChain Academy (Official Free Courses):** https://academy.langchain.com/
- **Pregel Paper (Google, 2010 — foundational BSP model):** https://research.google/pubs/pregel-a-system-for-large-scale-graph-processing/

---

## 4. API Versioning Note (Current vs Legacy Tutorials)

When consulting external blogs or videos, watch for outdated v0.x patterns:

- **Current (`>= 1.0.0`):** `from langchain.agents import create_agent` — *Replaces deprecated `langgraph.prebuilt.create_react_agent`.*
- **Current (`>= 1.0.0`):** `StateGraph(State, context_schema=..., input_schema=..., output_schema=...)` — *Replaces `config_schema`, `input`, and `output`.*
- **Current (`>= 1.0.0`):** `StateGraph(MessagesState)` — *Replaces deprecated `MessageGraph`.*
- **Current (`>= 1.0.0`):** `from langgraph.checkpoint.memory import InMemorySaver` — *Standard in-memory checkpointer.*

---

## 5. Internal Repository Links

- [Repository Roadmap](../docs/ROADMAP.md)
- [Learning Guide](../docs/LEARNING_GUIDE.md)
- [Prerequisites](../docs/PREREQUISITES.md)
- [Installation Guide](../docs/INSTALLATION.md)
- [Master Glossary](../docs/GLOSSARY.md)
