# References — Specialized Agents

## Official Documentation

- [LangChain Multi-Agent Overview](https://docs.langchain.com/oss/python/langchain/multi-agent) — Designing focused subagents with distinct prompts, tools, and contexts.
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Matching task complexity to the right agent/model tier.
- [LangGraph Graph API (`context_schema`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Injecting immutable permissions and configuration cleanly.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Durable runtime overview.

## API References & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

## Current (`>= 1.0.0`) vs. Deprecated APIs

| Use This (Current `>= 1.0.0`) | Instead Of (Deprecated / Legacy) | Notes |
| :--- | :--- | :--- |
| `from langchain.agents import create_agent` | `from langgraph.prebuilt import create_react_agent` | Unified v1 specialist factory supporting `tools`, `system_prompt`, `response_format`, and middleware. |
| `context_schema=...` + `Runtime[RoleContext]` | Mutable permission booleans inside graph state | Keeps auth/permissions immutable and out of checkpoints. |
| Code-enforced tool whitelists + startup validation | Prompt-only "do not use destructive tools" warnings | Real defense-in-depth against tool misuse or prompt injection. |
