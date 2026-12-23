# Notes — LangSmith Tracing

> Module: **14 — Testing & Observability** | Lesson: **05 — LangSmith Tracing**

## 1. Introduction

Traditional application logging struggles with agentic AI systems because a single user request can spawn nested graph super-steps, multiple LLM completions, parallel tool executions, and retry branches. **LangSmith tracing** captures every execution as a structured hierarchical **run tree**, turning opaque agent behavior into searchable, measurable spans with inputs, outputs, latency, tokens, errors, tags, and metadata.

## 2. What Is the Concept

LangSmith tracing automatically listens to LangGraph/LangChain callback events when `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY` are configured. Each `StateGraph` invocation becomes a root trace, while individual nodes, LLM calls, tools, and custom `@traceable`-decorated helpers become child spans linked by parent/child `run_id` references.

## 3. Why It Is Important

- **Instant root-cause visibility:** Inspect the exact prompt, retrieved documents, tool arguments, and model response at every node—not just the final string.
- **Multi-tenant & release filtering:** Attach `tags` and `metadata` (`tenant_id`, `env`, `release`) via `RunnableConfig` to slice latency, errors, and cost accurately.
- **Feeds evaluation automatically:** Real production traces can be curated directly into LangSmith regression datasets (Lesson 07).
- **Zero boilerplate for LangGraph:** Built-in callbacks trace nodes and edges automatically with no manual span start/stop plumbing required.

## 4. Core Concepts & Terminology

- **Trace / Run Tree:** The complete hierarchical execution tree for a single top-level request.
- **Span (Run):** One node, LLM call, tool invocation, or `@traceable` Python function inside the tree.
- **Environment variables (Current vs. Legacy):**
  - Current: `LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`, `LANGSMITH_ENDPOINT`.
  - Legacy (deprecated): `LANGCHAIN_TRACING_V2`, `LANGCHAIN_API_KEY`, `LANGCHAIN_PROJECT`, `LANGCHAIN_ENDPOINT`.
- **`@traceable`:** Decorator from `langsmith` that adds custom Python helpers (rerankers, regex scrubbers, DB lookups) into the active run tree.
- **Tags & Metadata:** Indexed labels (`["env:prod", "tier:enterprise"]`) and key-value dicts (`{"tenant_id": "acme", "prompt_version": "v4"}`) inherited by child spans via `RunnableConfig`.
- **`BaseCallbackHandler`:** `langchain_core` interface used internally by tracers—and ideal for offline span assertions in tests.

## 5. How It Works Internally

1. Calling `graph.invoke(payload, config={"tags": [...], "metadata": {...}, "callbacks": [...]})` creates a runtime callback manager.
2. As LangGraph executes each super-step, it invokes `on_chain_start`, `on_chain_end`, and `on_chain_error` with unique `run_id` and `parent_run_id` values, automatically propagating `tags` and `metadata` down into nested nodes, models, and tools.
3. When `LANGSMITH_TRACING=true`, LangSmith's background tracer batches and uploads spans asynchronously to `LANGSMITH_ENDPOINT` (so uploads do not block node execution).
4. Inside tests, attaching an in-memory `BaseCallbackHandler` lets you verify tag/metadata propagation and span hierarchy completely offline.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    REQ["graph.invoke(input, RunnableConfig)"] --> ROOT["Root Trace: rag-offline-demo\ntags and metadata attached"]
    ROOT --> CB["Callback Manager"]
    CB --> S1["Child Span: retrieve"]
    CB --> S2["Child Span: draft"]
    S1 --> CUS["Optional @traceable helper"]
    S2 --> LLM["LLM / Tool Child Span"]
    CB -. "async batch upload (LANGSMITH_TRACING=true)" .-> LS["LangSmith Project Dashboard"]
    CB -. "offline unit test" .-> MEM["InMemoryTraceCollector"]
```

## 7. Important APIs / Classes / Methods / Parameters

| API / Env Var | Module / Location | Purpose |
| :--- | :--- | :--- |
| `LANGSMITH_TRACING=true` | Environment variable | Enables automatic LangSmith tracing (replaces `LANGCHAIN_TRACING_V2`). |
| `LANGSMITH_API_KEY` | Environment variable | Authenticates trace uploads (replaces `LANGCHAIN_API_KEY`). |
| `LANGSMITH_PROJECT` | Environment variable | Groups traces by environment or service name. |
| `LANGSMITH_ENDPOINT` | Environment variable | Configures self-hosted or regional ingestion URL. |
| `@traceable(name=..., run_type=...)` | `langsmith` | Traces custom Python functions inside the parent graph trace. |
| `RunnableConfig` (`run_name`, `tags`, `metadata`, `callbacks`) | `langchain_core.runnables` | Attaches human-readable names, filters, and custom handlers per run. |
| `BaseCallbackHandler` | `langchain_core.callbacks` | Offline span collector / custom telemetry sink. |

## 8. Syntax & Code Explanations

```python
config = {
    "run_name": "rag-offline-demo",
    "tags": ["env:test", "module:14"],
    "metadata": {"tenant_id": "acme", "release": "1.0.0"},
    "callbacks": [collector],
}
result = graph.invoke({"question": "How does LangSmith tracing work?"}, config=config)
```

For custom non-LangChain helpers:

```python
from langsmith import traceable

@traceable(name="rerank_chunks", run_type="retriever")
def rerank_chunks(query: str, docs: list[str]) -> list[str]:
    return sorted(docs, key=lambda d: len(set(query.lower().split()) & set(d.lower().split())), reverse=True)
```

Calling `rerank_chunks` inside a LangGraph node automatically nests it beneath that node's span when tracing is active.

## 9. Step-by-Step Implementation

1. **Set modern environment variables** in `.env` or secret manager (`LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`).
2. **Use separate projects per environment** (e.g., `my-agent-dev`, `my-agent-staging`, `my-agent-prod`).
3. **Pass meaningful `run_name`, `tags`, and `metadata`** on every `invoke`/`ainvoke` call—especially `tenant_id`, `user_tier`, and `git_sha`.
4. **Decorate custom I/O helpers with `@traceable`** so blind spots (rerankers, SQL builders, guardrails) appear in the run tree.
5. **Redact sensitive fields before export** (scrub emails, tokens, and PII via input/output anonymizers or custom callbacks).
6. **Verify propagation offline** with a lightweight `BaseCallbackHandler` in CI tests.

## 10. Practical Examples

See the complete runnable offline script at [code/01_langsmith_tracing.py](./code/01_langsmith_tracing.py). It demonstrates:
- `InMemoryTraceCollector(BaseCallbackHandler)` capturing `retrieve` and `draft` node spans, tags, metadata, and error state completely offline.
- `resolve_tracing_env` confirming modern `LANGSMITH_*` environment variables are checked rather than deprecated `LANGCHAIN_*` variables.

```bash
pytest 14-testing-and-observability/05-langsmith-tracing/code/01_langsmith_tracing.py
```

## 11. Expected Output

*Illustrative Output (when executed in an environment with `langgraph>=1.0.0` installed):*

```text
PASS: test_tracing_config_and_callback_capture
PASS: test_resolve_tracing_env_uses_modern_vars
All 2 tracing checks passed.
```

## 12. Real-World Applications

- **Production incident triage:** Filter by `tag:env:prod` + `status:error` to jump straight to the failing node and exact prompt payload.
- **Cost & tenant attribution:** Group token spend by `metadata.tenant_id` or `metadata.feature`.
- **A/B prompt rollout:** Tag traffic with `prompt:v3` vs. `prompt:v4` to compare latency, tool error rate, and user feedback side by side.

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Automatic hierarchical visibility into every LangGraph node | Risk of accidentally logging PII/secrets if anonymization is omitted |
| Rich tag/metadata filtering for cost and error triage | High-volume production traffic benefits from sampling rules |
| Direct bridge from traces to evaluation datasets | Short-lived CLI scripts must flush background tracer queues before exit |

## 14. Common Mistakes & Troubleshooting

- **Using deprecated `LANGCHAIN_TRACING_V2` / `LANGCHAIN_API_KEY`:** Standardize on `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY` across all docs and deployments.
- **Missing traces in short-lived scripts:** Because LangSmith uploads asynchronously, call `langsmith.wait_for_all_tracers()` (or `Client().flush()`) before a script exits immediately.
- **Forgetting to pass `config` down to nested calls:** If a node manually invokes a sub-runnable without forwarding `RunnableConfig`, tags/metadata/parent linkage can break.
- **Dumping raw PII/API keys into traces:** Always redact secrets at ingress or configure LangSmith anonymizers / `hide_inputs` before enabling production tracing.

## 15. Best Practices

- Standardize tag formats as `key:value` (e.g., `env:prod`, `team:support`, `flow:refund`).
- Include immutable version metadata (`git_sha`, `prompt_version`, `model_name`) on every run.
- Keep separate LangSmith projects for dev, staging, CI, and production so noisy tests never skew prod alerts.
- Use sampling for high-throughput low-risk traffic while tracing 100% of errors and high-value paths.

## 16. Comparison with Related Concepts

| Tool / Concept | Focus | Granularity | Offline-Capable? |
| :--- | :--- | :--- | :--- |
| **Standard Python Logging** | Unstructured/structured text events | Flat lines | Yes |
| **`BaseCallbackHandler` Collector** | Custom in-process telemetry/test spies | Span events | Yes |
| **LangSmith Tracing** | Full AI run trees, prompts, tokens, costs | Hierarchical tree | No (SaaS/self-hosted) |
| **Time-Travel Checkpoints** | Replaying/forking actual graph state | Super-step state | Yes (`InMemorySaver`) |

## 17. Key Takeaways

- Always configure `LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY`, and `LANGSMITH_PROJECT` (not legacy `LANGCHAIN_*` names).
- Propagate `run_name`, `tags`, and `metadata` via `RunnableConfig` so production dashboards stay actionable.
- Use `@traceable` to cover non-LangChain helper logic inside the same trace tree.
- Protect privacy by redacting PII and secrets before they leave your process.

## 18. Interview Questions & Answers

1. **Q: Which environment variables enable LangSmith tracing in current `langgraph>=1.0.0` apps?**
   **A:** `LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`, and optionally `LANGSMITH_ENDPOINT`. These replace the legacy `LANGCHAIN_TRACING_V2` / `LANGCHAIN_API_KEY` / `LANGCHAIN_PROJECT` names.
2. **Q: How do you ensure a custom Python helper (e.g., a BM25 reranker) appears inside a LangGraph trace?**
   **A:** Decorate it with `@traceable` from `langsmith` (specifying a clear `name` and optional `run_type`). It automatically attaches as a child span under the active graph node's run tree.
3. **Q: Why is `tags` vs `metadata` distinction useful in LangSmith?**
   **A:** `tags` are short indexed categorical labels ideal for fast filtering (e.g., `env:prod`, `experiment:b`), whereas `metadata` stores structured key-value context (`tenant_id`, `git_sha`, `latency_budget_ms`) for rich inspection and grouping.
4. **Q: How do you test that tracing tags and metadata propagate correctly without network access?**
   **A:** Pass a lightweight `BaseCallbackHandler` subclass in `config["callbacks"]` during offline tests and assert the captured `on_chain_start` events include expected `tags` and `metadata`.
5. **Q: What security risk arises from enabling tracing in production, and how do you mitigate it?**
   **A:** Traces can capture raw prompts, tool results, and user PII or secrets. Mitigate with input/output PII redaction nodes, LangSmith anonymizer/hiding hooks, strict RBAC, and retention policies.

## 19. Official Documentation & References

- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability)
- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
