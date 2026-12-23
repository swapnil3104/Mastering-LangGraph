# References — Environment Setup

Curated installation, tooling, and project-layout references for `02-environment-setup`.

## Official LangGraph & Tooling Documentation

- [LangGraph Installation Guide](https://docs.langchain.com/oss/python/langgraph/install) — Official install instructions and optional packages.
- [LangGraph Python Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Supported Python versions and architecture overview.
- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart) — First runnable project walkthrough.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Package and class reference.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Release tags, changelogs, and compatibility notes.
- [uv Documentation](https://docs.astral.sh/uv/) — Fast Python project, venv, and lockfile management.
- [Python `venv` Documentation](https://docs.python.org/3/library/venv.html) — Standard-library virtual environments.
- [Python `importlib.metadata` Docs](https://docs.python.org/3/library/importlib.metadata.html) — Querying installed distribution versions programmatically.

## Repository Guides

- [Repository Installation Doc](../../docs/INSTALLATION.md)
- [python-setup.md](./python-setup.md)
- [installation.md](./installation.md)
- [project-structure.md](./project-structure.md)
- [first-langgraph-program.md](./first-langgraph-program.md)

## Current (`langgraph>=1.0.0`) vs Legacy Package Notes

| Use This (Current v1.0) | Avoid This (Legacy / Deprecated) | Why |
| :--- | :--- | :--- |
| `langgraph>=1.0.0` + `pydantic>=2` | Unpinned `langgraph<1.0` with Pydantic v1 | v1.0 aligns with Pydantic v2 and modern runtime APIs |
| `from langgraph.checkpoint.memory import InMemorySaver` | Legacy `MemorySaver` alias (prefer `InMemorySaver`) | Consistent naming across persistence docs |
| `langgraph-checkpoint-sqlite` / `langgraph-checkpoint-postgres` (installed only when needed) | Bundling unused database drivers in base installs | Keeps local and container environments minimal |
| `from langchain.agents import create_agent` | `from langgraph.prebuilt import create_react_agent` | Prebuilt agent helper moved to `langchain.agents` in v1.0 |
| `LANGSMITH_TRACING=true` & `LANGSMITH_API_KEY` | Legacy `LANGCHAIN_TRACING_V2` env var name | Preferred naming in current LangSmith observability docs |
