# Notes — Monitoring and Scaling

> Module: **13 — LangGraph Deployment** | Lesson: **08**

---

## 1. Introduction

Traditional web APIs spend 90% of their time executing fast CPU/DB queries and scale cleanly on CPU utilization. Production LangGraph agents break that assumption completely: a single worker pod might sit at **12% CPU** while juggling 10 concurrent runs blocked on 8-second LLM streams and slow external tools—leaving 200 new runs piling up in Redis. **Monitoring and Scaling** gives you agent-native observability and queue-driven capacity engineering so latency stays crisp without bankrupting your cloud or Postgres cluster.

## 2. What Is the Concept?

Monitoring and scaling a LangGraph Server blends two tightly coupled disciplines:

1. **Observability (LangSmith + Logs + Metrics):**
   - **Traces:** Step-by-step spans of nodes, tool calls, LLM prompts/tokens, and errors in **LangSmith** (or OpenTelemetry collectors).
   - **Structured Logs:** Single-line JSON logs carrying `trace_id`, `thread_id`, `run_id`, `assistant_id`, `tenant_id`, and `latency_ms`.
   - **Metrics:** Aggregated Prometheus/OTel counters and histograms covering latency, errors, queue depth, active jobs, token cost, and DB pool wait time.
2. **Capacity & Horizontal Scaling:**
   - Using **Little's Law** to compute required worker replicas from arrival rate (RPS) and average run duration.
   - Autoscaling on **queue depth / oldest queued run age** (rather than CPU %) with stabilization cooldowns.
   - Guarding downstream bottlenecks—especially **PostgreSQL `max_connections`** and **LLM provider RPM/TPM limits**.

## 3. Why It Is Important

- **Fast root-cause isolation:** Correlating an alert spike → Prometheus metric → JSON log → LangSmith trace cuts MTTR from hours to minutes.
- **Cost visibility:** Tracking tokens and USD per `assistant_id` / `tenant_id` catches runaway retry loops before a surprise invoice arrives.
- **Elastic responsiveness:** Queue-depth scaling absorbs traffic bursts before users see multi-minute queue waits.
- **Database protection:** Scaling pods blindly from 3 → 40 without connection-pool math can crash PostgreSQL with `too many clients already`.

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **SLI (Service Level Indicator)** | Measurable reliability metric (e.g., % of runs succeeding within 10s, TTFT `p95`). |
| **SLO (Service Level Objective)** | Target reliability threshold over a window (e.g., `99.5%` run success over 30 days). |
| **Error Budget** | Allowed failure allowance (`1 - SLO`, e.g., `0.5%` of runs over 30 days). |
| **Burn Rate** | Speed at which error budget is being consumed (`14.4x` burn exhausts a 30-day budget in ~2 days). |
| **TTFT (Time-to-First-Token)** | Latency from run submission until the first streamed LLM token reaches the client. |
| **Little's Law** | $L = \lambda \cdot W$: average concurrent in-flight runs equals arrival rate ($\lambda$) times average run duration ($W$). |
| **Queue Depth / Age** | Number of `"pending"` runs in Redis and age of the oldest waiting run—the primary autoscaling signal for agents. |
| **PgBouncer** | Lightweight connection pooler sitting in front of PostgreSQL so many stateless pods multiplex onto fewer DB connections. |

## 5. How It Works Internally

1. **Trace & Metadata Propagation:** LangGraph Server attaches `run_id`, `thread_id`, `assistant_id`, and caller metadata to every execution's LangSmith/OTel span tree automatically when `LANGSMITH_TRACING=true`.
2. **Metrics Scraping:** API and worker replicas expose Prometheus counters/histograms (run totals by status, run duration buckets, active jobs, queue backlog, DB pool saturation).
3. **Autoscaling Control Loop (HPA / KEDA):**
   - KEDA queries Redis queue length or Prometheus `langgraph_pending_runs` every 15–30s.
   - Desired replicas = `ceil((active_runs + pending_runs) / (N_JOBS_PER_WORKER * target_utilization))`, clamped to `[min_replicas, max_replicas]`.
   - Scale-up reacts fast (e.g., `0–30s`); scale-down waits through a stabilization cooldown (e.g., `300s`) so replicas don't thrash during bursty traffic.
4. **Connection Pool Guard:** Total worst-case Postgres connections = `max_replicas × DATABASE_POOL_MAX_SIZE + migration/admin reserve`. That sum must stay strictly below `max_connections` (or route through PgBouncer).

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    API["API Replicas (1..N)"] --> RD[("Redis Queue")]
    RD --> W["Worker Pool (1..N)"]
    W --> PG[("PostgreSQL via PgBouncer")]

    API -. "Traces + Metadata" .-> LS["LangSmith / OTel Collector"]
    W -. "Traces + Tokens" .-> LS
    API -. "JSON Logs" .-> LOG["Log Store (Loki / Datadog)"]
    W -. "Metrics (/metrics)" .-> PROM["Prometheus"]

    PROM --> ALERT["Alertmanager (SLO Burn Rate)"]
    PROM --> KEDA["KEDA / HPA (Queue Depth + Cooldown)"]
    KEDA -. "Scale replicas (capped by DB pool & LLM quota)" .-> W
```

## 7. Important APIs, Classes, Methods & Parameters

### Essential Agent Metrics Matrix

| Metric Name | Type | Key Labels | Why Track It |
| :--- | :--- | :--- | :--- |
| `langgraph_runs_total` | Counter | `graph_id`, `assistant_id`, `status` | Success rate SLI & error-rate spikes |
| `langgraph_run_duration_seconds` | Histogram | `graph_id`, `assistant_id` | End-to-end `p50`/`p95`/`p99` latency |
| `langgraph_ttft_seconds` | Histogram | `graph_id`, `model` | Perceived responsiveness on SSE chat |
| `langgraph_pending_runs` | Gauge | `graph_id` | Primary queue-depth autoscaling signal |
| `langgraph_active_runs` | Gauge | `replica` | Saturation vs. `N_JOBS_PER_WORKER` |
| `langgraph_oldest_pending_age_seconds` | Gauge | `graph_id` | Catches starvation even at moderate queue depth |
| `langgraph_tokens_total` | Counter | `assistant_id`, `tenant_id`, `direction` | Cost attribution & anomaly detection |
| `db_pool_wait_seconds` | Histogram | `pool` | Early warning before Postgres exhaustion |

### Little's Law Quick Reference

Given:
- Peak arrival rate $\lambda = 6$ runs/second
- Average run duration $W = 5$ seconds
- Headroom factor = $1.25$ (25% buffer)
- `N_JOBS_PER_WORKER = 10` concurrent runs/replica

$$
L = \lambda \cdot W = 6 \times 5 = 30 \text{ concurrent runs}
$$

$$
\text{replicas} = \left\lceil \frac{30 \times 1.25}{10} \right\rceil = \left\lceil 3.75 \right\rceil = 4 \text{ replicas}
$$

And check Postgres pool capacity (say `DATABASE_POOL_MAX_SIZE = 15`, `max_replicas = 8`):
- $8 \times 15 = 120$ connections (reserve ≥ 20% for admin/migrations → ensure Postgres `max_connections >= 150`, or place **PgBouncer** in front).

## 8. Syntax & Code Explanations

### Structured JSON Log Helper (Correlating Logs ↔ LangSmith Traces)

```python
import json
import logging
from datetime import datetime, timezone


def log_run_event(
    logger: logging.Logger,
    event: str,
    *,
    thread_id: str,
    run_id: str,
    assistant_id: str,
    tenant_id: str,
    latency_ms: float | None = None,
    status: str | None = None,
) -> None:
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "event": event,
        "thread_id": thread_id,
        "run_id": run_id,
        "assistant_id": assistant_id,
        "tenant_id": tenant_id,
    }
    if latency_ms is not None:
        record["latency_ms"] = round(latency_ms, 2)
    if status is not None:
        record["status"] = status
    logger.info(json.dumps(record, separators=(",", ":")))
```

### Passing Trace Tags & Metadata via `langgraph-sdk`

```python
await client.runs.create(
    thread_id=thread_id,
    assistant_id="support_agent",
    input={"messages": [{"role": "user", "content": "Help with invoice #91"}]},
    metadata={
        "tenant_id": "acme",
        "release": "1.3.0",
        "channel": "web",
    },
    config={"tags": ["prod", "billing"]},
)
```

## 9. Step-by-Step Implementation

1. **Enable LangSmith tracing** (`LANGSMITH_TRACING=true`, dedicated `LANGSMITH_PROJECT` per tier).
2. **Standardize structured JSON logs** containing `run_id`, `thread_id`, `assistant_id`, and `tenant_id` (with secret redaction enabled!).
3. **Define 3–4 clear SLOs** (e.g., Run Success Rate ≥ 99.5%, TTFT `p95` ≤ 1.8s, Queue Wait `p95` ≤ 2.0s).
4. **Compute initial replica count via Little's Law** and verify Postgres connection headroom (`max_replicas × pool_max`).
5. **Configure queue-depth autoscaling** (e.g., KEDA ScaledObject targeting `langgraph_pending_runs` or Redis list length) with fast scale-up and 300s scale-down cooldown.
6. **Add multi-window burn-rate alerts** so paging triggers on real SLO impact rather than transient 1-minute blips.

## 10. Practical Examples

### Example A: KEDA `ScaledObject` Concept (Queue-Depth Autoscaling)

```yaml
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata:
  name: langgraph-worker-scaler
spec:
  scaleTargetRef:
    name: langgraph-worker
  minReplicaCount: 2
  maxReplicaCount: 16
  cooldownPeriod: 300
  pollingInterval: 15
  triggers:
    - type: prometheus
      metadata:
        serverAddress: http://prometheus:9090
        metricName: langgraph_pending_runs
        threshold: "10"
        query: sum(langgraph_pending_runs)
```

### Example B: Multi-Window Burn-Rate Alert Rule

- **Page immediately (P1):** 1-hour error rate > `14.4 × (1 - SLO)` **AND** 5-minute error rate > `14.4 × (1 - SLO)` (prevents false pages on tiny spikes).
- **Ticket / Slack (P2):** 6-hour error rate > `6 × (1 - SLO)` **AND** 30-minute error rate > `6 × (1 - SLO)`.

### Example C: Offline SLO, Little's Law & Autoscaler Simulator

See [code/01_monitoring_and_scaling.py](./code/01_monitoring_and_scaling.py) for a runnable pure-Python toolkit computing error budgets/burn rates, Little's Law worker sizing, Postgres connection-pool safety checks, and hysteresis-aware queue-depth autoscaling decisions.

## 11. Expected Output

> **Illustrative Expected Output:** Below is representative output from running the capacity planning and autoscaling checks.

```text
Little's Law Sizing (6.0 RPS, 5.0s avg, 10 jobs/worker, 1.25x headroom):
  concurrent_runs=30.0 -> recommended_replicas=4
Postgres Pool Guard (max_replicas=8, pool_max=15, pg_max=150): SAFE (120/150)
SLO Burn Rate (99.5% target, 4.0% observed errors): 8.0x -> ALERT (ticket)
Autoscaler step (pending=55, current=3, elapsed=60s): SCALE UP -> 6 replicas
```

Running `python code/01_monitoring_and_scaling.py` executes all offline assertions cleanly.

## 12. Real-World Applications

- **Peak-Hour Support Spikes:** Scaling from 3 replicas overnight to 18 replicas during Monday morning traffic using Redis queue depth while capping at LLM RPM ceilings.
- **Cost Anomaly Detection:** Per-tenant token dashboards alerting immediately when an infinite tool loop jumps daily spend by 5×.
- **Quality + Reliability Dashboards:** Combining LangSmith human feedback scores (`thumbs_down`) alongside `p95` latency and error rate in one release scorecard.

## 13. Advantages & Limitations

### Advantages
- Queue-depth scaling matches the real I/O-bound concurrency profile of LLM agents.
- Little's Law replaces guesswork capacity planning with repeatable math.
- Error budgets align engineering velocity with user-visible reliability.

### Limitations
- **Scaling past LLM quotas backfires:** Adding 30 worker replicas when your OpenAI/Anthropic tier is rate-limited just converts Redis queueing into `429` retry storms.
- **Sampling trade-off on traces:** High-volume apps may trace 100% of errors and slow runs while sampling successful runs (e.g., 10–25%) to manage observability cost.
- **Postgres IOPS / lock contention:** Even with PgBouncer, write-heavy checkpointing scales only so far before requiring TTL pruning, read replicas, or partitioning.

## 14. Common Mistakes & Troubleshooting

| Symptom | Root Cause | Fix |
| :--- | :--- | :--- |
| Replicas stay at `min=2` while queues pile up | HPA scaled on CPU % instead of queue depth | Switch to KEDA / Prometheus queue depth & oldest-pending-age metrics. |
| `psycopg: too many clients already` after scale-up | `max_replicas × DATABASE_POOL_MAX_SIZE > max_connections` | Cap `max_replicas`, lower `pool_max`, or deploy PgBouncer. |
| Pods flap 4 → 12 → 4 → 12 every 2 minutes | No scale-down cooldown / stabilization window | Set `cooldownPeriod: 300` (5 min) and step-limited scale-down policies. |
| High alert fatigue at 3 AM | Alerting on raw single-minute error spikes | Use multi-window SLO burn-rate alerts. |
| Cannot locate user's failing run in LangSmith | Missing `run_id`/`thread_id`/`tenant_id` in logs | Log structured JSON with correlation IDs on every API & worker event. |

## 15. Best Practices

1. **Autoscale on queue depth + oldest queued run age**, never CPU % alone.
2. **Always check Postgres pool math and LLM RPM/TPM limits** before raising `max_replicas`.
3. **Never add unbounded high-cardinality labels** (like raw `user_id` or `thread_id`) to Prometheus metrics—put those in **logs and LangSmith traces**, not metric labels!
4. **Use stabilization cooldowns** (3–5 min) on scale-down so bursts don't cause pod thrashing.
5. **Pair reliability SLOs with cost-per-run and quality-score tracking** in LangSmith.

## 16. Comparison with Related Concepts

| Signal Type | Cardinality | Best Used For | Storage |
| :--- | :--- | :--- | :--- |
| **Metrics (Prometheus)** | Low (`graph_id`, `status`) | Dashboards, alerting, autoscaling | Time-series DB |
| **Structured Logs** | High (`run_id`, `thread_id`) | Discrete events, auditing, debugging | Loki / Datadog / CloudWatch |
| **Traces (LangSmith / OTel)** | High (full span tree + prompts) | Step-level latency, prompt/tool inspection, evals | LangSmith / Tempo |

## 17. Key Takeaways

- LangGraph agents are I/O-bound and queue-driven—size with Little's Law ($L = \lambda \cdot W$) and autoscale on **queue depth / age**, not CPU %.
- Guard downstream bottlenecks: keep `max_replicas × DATABASE_POOL_MAX_SIZE` safely below PostgreSQL `max_connections` (or use PgBouncer), and respect LLM RPM/TPM limits.
- Keep Prometheus labels low-cardinality; put `thread_id`/`run_id`/`tenant_id` in structured JSON logs and LangSmith traces.
- Drive paging from multi-window SLO burn-rate alerts rather than noisy instant thresholds.

## 18. Interview Questions & Answers

**Q1: Why is CPU-based HPA usually a poor autoscaling trigger for LangGraph Server?**
*A:* Agent runs spend most of their wall-clock time waiting on network I/O (LLM streaming APIs, MCP tools, vector search), so worker CPU utilization stays low even when all `N_JOBS_PER_WORKER` slots are saturated and hundreds of runs are backing up in Redis. Queue depth and oldest pending run age directly measure unmet demand.

**Q2: Apply Little's Law: if peak traffic is 8 runs/sec, average run duration is 6s, and each worker handles 12 concurrent runs, how many replicas do you need with 25% headroom?**
*A:* $L = \lambda \cdot W = 8 \times 6 = 48$ concurrent runs. With 25% headroom, $48 \times 1.25 = 60$. Dividing by 12 jobs/worker gives $\lceil 60 / 12 \rceil = 5$ worker replicas.

**Q3: Why shouldn't you attach `thread_id` or `user_id` as a Prometheus metric label?**
*A:* Every unique combination of label values creates a separate time series in memory. Unbounded high-cardinality IDs cause cardinality explosions that can crash Prometheus with OOMs. Keep metric labels bounded (`graph_id`, `assistant_id`, `status`) and put `thread_id`/`user_id` in structured logs and LangSmith traces.

**Q4: How can autoscaling LangGraph Server replicas accidentally cause an outage in PostgreSQL?**
*A:* Each replica maintains a connection pool (`DATABASE_POOL_MAX_SIZE`). If scaling up pushes `replicas × pool_max` past PostgreSQL's `max_connections`, new pods and existing queries fail with `too many clients already`. Prevent this by capping `max_replicas`, sizing pools conservatively, and placing PgBouncer in front of Postgres.

**Q5: What happens when you scale past your LLM provider's rate limit?**
*A:* Extra workers concurrently fire more LLM requests, triggering waves of `429 Too Many Requests` errors, exponential backoff retries, higher tail latency, and wasted queue throughput. Pair autoscaling with an upper concurrency cap or token-aware rate limiter aligned to your provider tier.

**Q6: Why use multi-window burn-rate alerts instead of alerting whenever error rate > 1% for 1 minute?**
*A:* Single-minute thresholds fire constantly during low-traffic blips or brief upstream hiccups, causing alert fatigue. Multi-window burn-rate alerts require both a long and short window to burn error budget rapidly, ensuring pages reflect real user-visible SLO risk.

## 19. Official Documentation & References

- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability)
- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
