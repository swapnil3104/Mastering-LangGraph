# Notes — Performance Monitoring

> Module: **14 — Testing & Observability** | Lesson: **08 — Performance Monitoring**

## 1. Introduction

A LangGraph agent can achieve 98% accuracy and still fail in production if its `p95` response time climbs to 25 seconds, a single node silently loops 10 times, or an oversized context prompt triples monthly LLM bills. **Performance monitoring** gives engineers node-level latency visibility, token and USD cost accounting, tail-latency tracking (`p50`/`p95`/`p99`), and enforceable budget gates.

## 2. What Is the Concept

Performance monitoring instruments LangGraph executions to collect structured **SLIs (Service Level Indicators)**:
- **Latency:** end-to-end duration, Time to First Token (TTFT), and per-node execution time (`time.perf_counter`).
- **Usage & Cost:** `input_tokens`, `output_tokens`, cached tokens, model name, and estimated USD cost per node/run.
- **Efficiency & Reliability:** tool-call count, recursion step count, error rate, and retry rate.
- **Budget Enforcement:** automated alerts or assertions when metrics exceed defined SLA ceilings.

## 3. Why It Is Important

- **Averages hide painful user experiences:** A 2 s average can mask a 14 s `p95` latency spike affecting 1 in 20 users.
- **Prevents silent cost blowups:** Unbounded message histories or accidental upgrades to a frontier model multiply token spend overnight.
- **Focuses optimization on real bottlenecks:** Node-level attribution tells you immediately whether latency lives in retrieval, reranking, a slow tool, or final synthesis.
- **Supports capacity & pricing decisions:** Accurate per-request USD cost enables sustainable unit economics and tenant quotas.

## 4. Core Concepts & Terminology

- **TTFT (Time to First Token):** Elapsed time from request start until the user sees the first streamed token (critical for perceived responsiveness).
- **End-to-End Latency:** Total wall-clock time from `START` to `END`.
- **Percentiles (`p50`, `p95`, `p99`):** `p95` means 95% of requests completed at or below that latency; always alert on tail percentiles rather than means.
- **Token Accounting:** Reading `response.usage_metadata` (`input_tokens`, `output_tokens`, `total_tokens`) from chat models and mapping them through a versioned model pricing table.
- **Cost Attribution:** Tagging traces/metrics with `tenant_id`, `feature`, `model`, and `env` to track spend by business unit.
- **SLI / SLO / Error Budget:** Quantitative reliability/latency targets (e.g., `p95 < 3000 ms`, `cost_per_run <= $0.01`, `error_rate < 0.5%`).

## 5. How It Works Internally

Every LangGraph run emits start/end timestamps per node (via callbacks, LangSmith tracing, or lightweight wrappers inside nodes):
1. Record monotonic start time with `time.perf_counter()` (immune to system wall-clock adjustments).
2. Capture LLM `usage_metadata` (`input_tokens`, `output_tokens`) returned inside `AIMessage` responses.
3. Compute `cost_usd = (in_tok * in_price + out_tok * out_price) / 1_000_000`.
4. Aggregate `NodeMetric` records into a `RunTelemetry` summary and compare against per-run token/cost budgets.
5. Over rolling windows, calculate nearest-rank percentiles (`p50`, `p95`, `p99`) per node, route, and model tier to detect regressions immediately.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    IN["Incoming Prompt"] --> N1["retrieve node\n(perf_counter timer)"]
    N1 --> N2["generate node\n(timer + tokens + cost)"]
    N2 --> OUT["END: Final Response"]
    N1 -. "NodeMetric(retrieve)" .-> TEL["RunTelemetry Aggregator"]
    N2 -. "NodeMetric(generate)" .-> TEL
    TEL --> B{"Within token, cost,\nand p95 budgets?"}
    B -- "Yes" --> OK["Healthy Run / Emit Dashboard Metrics"]
    B -- "No" --> ALT["Alert / Budget Gate Failure"]
```

## 7. Important APIs / Classes / Methods / Parameters

| API / Mechanism | Module / Location | Purpose |
| :--- | :--- | :--- |
| `time.perf_counter()` | Python stdlib `time` | High-resolution monotonic clock for accurate node timing. |
| `AIMessage.usage_metadata` | `langchain_core.messages` | Standardized dict with `input_tokens`, `output_tokens`, `total_tokens`. |
| `BaseCallbackHandler` | `langchain_core.callbacks` | Non-intrusive hook for capturing node/LLM timings and usage across all graphs. |
| `LANGSMITH_TRACING` / `LANGSMITH_API_KEY` | Environment vars | Streams latency, token, and cost metrics into LangSmith dashboards. |
| `LANGSMITH_PROJECT` | Environment var | Isolates production monitoring metrics from dev/test traffic. |
| `stream_mode="messages"` | `CompiledStateGraph` | Streams tokens incrementally to minimize perceived TTFT. |

## 8. Syntax & Code Explanations

```python
def estimate_cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    in_price, out_price = PRICING_PER_1M[model]
    return (input_tokens * in_price + output_tokens * out_price) / 1_000_000.0
```

Using a nearest-rank percentile helper avoids external heavy dependencies in offline tests:

```python
def percentile(values: list[float], pct: float) -> float:
    ordered = sorted(values)
    rank = max(1, math.ceil((pct / 100.0) * len(ordered)))
    return ordered[rank - 1]
```

## 9. Step-by-Step Implementation

1. **Define explicit budgets per workflow:** E.g., max tokens/run, max USD/run, `p95` end-to-end latency, max tool calls/run.
2. **Instrument node latency and token usage:** Use `BaseCallbackHandler` or LangSmith automatic tracing; avoid duplicating noisy timing boilerplate in production nodes.
3. **Maintain a centralized pricing table:** Version per-1M-token rates separately so price updates do not require code rewrites.
4. **Track percentiles across cohorts:** Split metrics by route, model tier, and tenant—not just globally.
5. **Add offline budget assertions to CI:** Catch accidental prompt bloat or redundant node calls before deploy.
6. **Optimize top bottlenecks first:**
   - Fan out independent tool/retrieval calls in parallel.
   - Route simple queries to smaller/faster models (*model tiering*).
   - Trim/summarize old conversation history before model calls.
   - Stream responses (`stream_mode="messages"`) to improve TTFT.

## 10. Practical Examples

See the complete runnable offline example at [code/01_performance_monitoring.py](./code/01_performance_monitoring.py). It verifies:
- Node-level `perf_counter()` timings across `retrieve` and `generate`.
- Token accounting and `estimate_cost_usd` calculation using `PRICING_PER_1M`.
- Per-run budget enforcement (`total_tokens <= 250`, `total_cost_usd <= 0.001`).
- Nearest-rank `p95` percentile computation across multiple runs.

```bash
pytest 14-testing-and-observability/08-performance-monitoring/code/01_performance_monitoring.py
```

## 11. Expected Output

*Illustrative Output (when executed in an environment with `langgraph>=1.0.0` installed):*

```text
Observed p95 latency: 0.042 ms across 5 runs
PASS: test_budget_enforcement_and_p95
PASS: cost estimation formula verified
```

*(Note: local simulated timings are sub-millisecond; live LLM calls typically measure in hundreds to thousands of milliseconds.)*

## 12. Real-World Applications

- **SaaS multi-tenant assistants:** Enforce monthly token/USD quotas per customer tier and alert before overages.
- **High-traffic customer chat:** Monitor TTFT and `p95` latency continuously during peak traffic events.
- **Model-routing optimization:** Prove dynamic routing (small model for triage, large model for complex synthesis) cuts cost by 50–70% without hurting accuracy.

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Exposes tail latency and cost regressions before users complain | Static pricing tables must be updated when providers change rates |
| Pinpoints slow nodes and bloated prompts accurately | Local offline timings do not reflect real network/LLM queuing variance |
| Enables data-driven model tiering and caching | Overly aggressive alerts cause pager fatigue if not calibrated |

## 14. Common Mistakes & Troubleshooting

- **Measuring with `time.time()` instead of `time.perf_counter()`:** Wall-clock time can jump backward during NTP syncs, producing negative latencies.
- **Monitoring only average latency:** A few 30-second timeouts disappear in an average while wrecking real user satisfaction. Always track `p50`/`p95`/`p99`.
- **Counting only `output_tokens`:** Agentic RAG loops often resend huge system prompts and tool outputs on every turn, making `input_tokens` dominate total spend.
- **Ignoring loop step counts:** A workflow that jumps from 2 to 6 super-steps triples both latency and cost even if single-call latency looks unchanged.

## 15. Best Practices

- Measure both **per-node** and **end-to-end** latency so optimization targets are unambiguous.
- Separate *offline structural budget checks* (token count, step count) from *live latency alerts* (TTFT, `p95`).
- Tag metrics with `model`, `prompt_version`, and `tenant_id` for rapid cost attribution.
- Pair performance budgets with quality evaluations (Lesson 07) so speed optimizations never silently degrade answer accuracy.

## 16. Comparison with Related Concepts

| Metric | What It Measures | Why It Matters | Typical Target Example |
| :--- | :--- | :--- | :--- |
| **TTFT** | Time until first streamed token | Perceived speed in chat UIs | `p95 < 800 ms` |
| **End-to-End `p95`** | Total workflow completion time | SLA & timeout safety | `p95 < 5000 ms` |
| **Tokens / Run** | Total input + output tokens | Context bloat & cost proxy | `< 4,000 tokens` |
| **USD / Run** | Estimated inference cost | Unit economics & margin | `< $0.02 / run` |

## 17. Key Takeaways

- Track `p50`/`p95`/`p99`, TTFT, token usage, and USD cost—never averages alone.
- Use `time.perf_counter()` and `AIMessage.usage_metadata` for reliable, provider-agnostic telemetry.
- Enforce token and step budgets early in CI, and optimize bottlenecks using parallel fan-out, context trimming, caching, and model tiering.

## 18. Interview Questions & Answers

1. **Q: Why should you monitor `p95` and `p99` latency instead of mean latency for AI agents?**
   **A:** LLM latencies are heavily right-skewed due to retries, long outputs, and provider queuing. Mean latency hides severe tail delays experienced by a meaningful slice of users, whereas `p95`/`p99` surface them clearly.
2. **Q: Why should you use `time.perf_counter()` rather than `time.time()` for node timing?**
   **A:** `perf_counter()` is monotonic and highest-resolution, so it is unaffected by system clock adjustments/NTP skew during a run.
3. **Q: What are the most effective levers to cut latency and cost in a LangGraph agent?**
   **A:** Parallelizing independent tool/retrieval nodes, model tiering (small models for routing/extraction), trimming or summarizing long histories, prompt caching, strict `recursion_limit`, and streaming (`stream_mode="messages"`) for TTFT.
4. **Q: Why do `input_tokens` often dominate cost in multi-step tool-calling agents?**
   **A:** Every iteration of the agent loop re-sends the system prompt, tool definitions, prior messages, and accumulated `ToolMessage` payloads—causing quadratic token growth unless history is trimmed or summarized.
5. **Q: How do you attribute LangSmith performance metrics to individual customers or features?**
   **A:** Pass `tags` and `metadata` (such as `tenant_id`, `feature`, `tier`) in `RunnableConfig` on every invocation so dashboards can slice latency, tokens, and cost per cohort.

## 19. Official Documentation & References

- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability)
- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
