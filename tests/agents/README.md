# Agent Tests

End-to-end and behavioral test suites for tool-using, RAG, multi-agent, and project-level graphs (Modules `07`–`15`) belong in this directory.

## Testing Guidelines

1. **Stay deterministic and offline in CI:** Use fake/mock chat models, stubbed tools, and `InMemorySaver` / `InMemoryStore` so tests run cleanly without API keys or network calls.
2. **Isolate threads:** Reuse the `thread_config` or `make_thread_config` fixtures from [`../conftest.py`](../conftest.py) so checkpointed tests never leak state across runs.
3. **Assert behavior, not exact prose:** Verify chosen routes, tool call arguments, state transitions, loop termination (`recursion_limit`), interrupt payloads, and resume outputs.
4. **Mark live LLM tests separately:** If adding optional live-provider evals, guard them behind a pytest marker (e.g., `@pytest.mark.live`) and environment variable checks.

## Naming & Execution

- Name test files `test_<agent_or_project>_agent.py`.
- Run offline agent tests with:

```bash
pytest tests/agents
```

See [Module 14 — Testing and Observability](../../14-testing-and-observability/README.md) for full patterns including mocking tools and trajectory evaluation.
