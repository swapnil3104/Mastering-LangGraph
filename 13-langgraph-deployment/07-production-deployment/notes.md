# Notes — Production Deployment

> Module: **13 — LangGraph Deployment** | Lesson: **07**

---

## 1. Introduction

Deploying an agent server for the first time feels deceptively easy—until your first rolling update kills 14 in-flight runs mid-tool-call, a schema change breaks old replicas during a blue/green swap, or a single runaway customer script burns through your entire OpenAI RPM quota in 90 seconds. **Production Deployment** turns a working Docker container into a resilient, zero-downtime service engineered for real operational failure modes.

## 2. What Is the Concept?

Production deployment encompasses the operational controls surrounding your LangGraph Server replicas:

1. **Hosting Topology** — choosing between **LangSmith Cloud** (fully managed), **Hybrid / BYOC** (data plane in your VPC, control plane managed), or **Self-Hosted** (full infra control in Kubernetes/ECS).
2. **Traffic & Lifecycle Safety** — startup/liveness/readiness probes, graceful `SIGTERM` draining, and `terminationGracePeriodSeconds` tuned to agent run lengths.
3. **Database & Schema Safety** — expand/contract Postgres migrations, automated backups with Point-in-Time Recovery (PITR), and bounded connection pools (PgBouncer if replica count is high).
4. **Release & Abuse Protection** — canary rollouts with automated metric gates and per-tenant rate limiting (`429` + `Retry-After`).

## 3. Why It Is Important

- **Zero-downtime releases:** Proper draining and probes let teams deploy multiple times per day without breaking live chats.
- **Blast-radius containment:** Canary stages catch bad prompts, latency spikes, or tool regressions on 5% of traffic before hitting 100% of users.
- **Cost & quota protection:** Per-tenant rate limits keep one abusive or buggy client from starving all other tenants or exhausting LLM budgets.
- **Recoverability:** Tested Postgres backups and immutable image tags guarantee fast recovery during incidents.

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **Liveness Probe** | Checks if the process event loop is alive (e.g., `GET /ok`). Failure triggers a container **restart**. |
| **Readiness Probe** | Checks if the replica can safely accept new traffic (Postgres OK, Redis OK, migrations complete, **not draining**). Failure removes it from the load balancer without killing it. |
| **Graceful `SIGTERM` Drain** | On shutdown signal: stop accepting new runs → mark readiness `503` → let active runs finish/checkpoint up to grace period → close DB/Redis pools. |
| **Expand/Contract Migration** | Backward-compatible two-step DB migration so old and new app replicas can run simultaneously during rollout. |
| **Canary Rollout** | Routing a small percentage of traffic (`5% → 25% → 50% → 100%`) to a new release while evaluating error rate and latency gates. |
| **Token Bucket** | Rate-limiting algorithm allowing short bursts up to `capacity` while enforcing sustained `refill_rate` per tenant. |
| **PITR (Point-in-Time Recovery)** | Continuous Postgres WAL archiving enabling restore to any exact second before accidental data loss. |

## 5. How It Works Internally

1. **Startup & Probe Gating:** A new replica initializes DB/Redis pools, runs/verifies migrations, loads graph modules, and passes its `startupProbe`. Once healthy, its `readinessProbe` returns `200`, and the load balancer adds it to the active pool.
2. **Rolling Replacement (`SIGTERM`):**
   - Orchestrator sends `SIGTERM` to an old replica.
   - A `preStop` hook (e.g., `sleep 5`) lets kube-proxy / ALB finish removing the pod IP before refusing connections.
   - Replica flips `draining=True` so readiness returns `503` immediately.
   - Worker stops dequeuing new runs and waits for in-flight supersteps/runs to complete (or persist checkpoints cleanly) before `terminationGracePeriodSeconds` expires.
   - DB and Redis pools close cleanly; process exits `0`.
3. **Canary Gate Evaluation:** Between traffic stages, CI/CD compares candidate error rate and `p95` latency against SLO thresholds; any breach triggers immediate rollback to the previous image revision.

## 6. Architecture & Execution Flow

```mermaid
flowchart TB
    U["Clients"] --> EDGE["TLS / WAF / Rate Limiter / Load Balancer"]
    EDGE -- "95% Stable" --> STABLE["Deployment v1.2.0 (Pods 1..N)"]
    EDGE -- "5% Canary" --> CANARY["Deployment v1.3.0 (Pod C)"]

    subgraph Lifecycle["Graceful Pod Shutdown"]
        SIG["SIGTERM received"] --> DR["Flip draining=True (Readiness -> 503)"]
        DR --> WAIT["Stop dequeuing & drain active runs"]
        WAIT --> CLOSE["Flush OTel/LangSmith & close pools"]
    end

    STABLE --> PG[("Managed Postgres (Multi-AZ + PITR)")]
    CANARY --> PG
    STABLE --> RD[("Managed Redis (HA + TLS)")]
    CANARY --> RD
    CANARY -. "Gate check: error_rate & p95" .-> PROM["Promote or Auto-Rollback"]
```

## 7. Important APIs, Classes, Methods & Parameters

### Hosting Topology Decision Matrix

| Criterion | LangSmith Cloud | Hybrid / BYOC | Self-Hosted (K8s / ECS) |
| :--- | :--- | :--- | :--- |
| **Setup Speed** | Fastest (minutes) | Moderate | Slowest (weeks) |
| **Data Residency** | Managed LangChain VPC | Your VPC (data stays private) | Your VPC / on-prem |
| **Ops Burden** | Lowest (managed PG/Redis/scaling) | Low–Medium | Highest (you operate PG, Redis, HA, upgrades) |
| **Custom Infra Hooks** | Standard `langgraph.json` | High | Complete control |

### Kubernetes Probe & Shutdown Knobs

| Field | Recommended Starting Value | Why |
| :--- | :--- | :--- |
| `livenessProbe.path` | `/ok` | Lightweight; must **never** fail just because Postgres blipped (causes restart storms). |
| `readinessProbe.path` | `/ready` (custom route or check) | Removes pod from LB when DB/Redis unavailable or `draining=True`. |
| `terminationGracePeriodSeconds` | `120`–`300` | Long enough for active supersteps/runs to checkpoint cleanly. |
| `lifecycle.preStop` | `sleep 5` | Covers load-balancer endpoint deregistration propagation delay. |
| `strategy.rollingUpdate.maxUnavailable` | `0` | Keeps full serving capacity during rollout. |

## 8. Syntax & Code Explanations

### Kubernetes Deployment Snippet (Probes + Graceful Drain)

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: langgraph-server
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxUnavailable: 0
      maxSurge: 1
  template:
    spec:
      terminationGracePeriodSeconds: 180
      containers:
        - name: api
          image: registry.example.com/support-agent:1.3.0
          ports:
            - containerPort: 8000
          lifecycle:
            preStop:
              exec:
                command: ["/bin/sh", "-c", "sleep 5"]
          livenessProbe:
            httpGet:
              path: /ok
              port: 8000
            initialDelaySeconds: 10
            periodSeconds: 10
            failureThreshold: 3
          readinessProbe:
            httpGet:
              path: /ok
              port: 8000
            initialDelaySeconds: 5
            periodSeconds: 5
            failureThreshold: 2
          resources:
            requests:
              cpu: "500m"
              memory: "1Gi"
            limits:
              memory: "2Gi"
```

> **Note:** On a custom FastAPI/Starlette extension via `http.app`, expose a dedicated `/ready` endpoint that checks DB ping, Redis ping, and `not state.draining` so liveness and readiness stay decoupled.

## 9. Step-by-Step Implementation

1. **Choose hosting model** (LangSmith Cloud for speed; Hybrid/BYOC for VPC data residency; Self-Hosted for full K8s/on-prem control).
2. **Provision HA data services:** Managed Multi-AZ PostgreSQL (`pgvector`, PITR enabled, encrypted TLS) and HA Redis (`rediss://`).
3. **Decouple liveness vs. readiness** and implement a `SIGTERM` drain handler returning `503` on `/ready`.
4. **Enforce expand/contract migrations** as a separate CI/CD pre-deploy job (never let 10 replicas race schema changes simultaneously).
5. **Add edge & app-level tenant rate limiting** returning `429` with `Retry-After`.
6. **Configure canary rollout stages** (`5% → 25% → 50% → 100%`) with automated rollback triggers.
7. **Run a production go-live rehearsal** (simulate killing a pod mid-stream and restoring Postgres from backup into staging).

## 10. Practical Examples

### Example A: Pre-Deploy Migration Gate (Expand / Contract)

- **Release N (Expand):** Add nullable column `tenant_tier` with default; deploy code that writes both old and new fields.
- **Backfill Job:** Run batched idempotent SQL backfill without locking hot tables.
- **Release N+1 (Contract):** Switch reads exclusively to `tenant_tier`, then drop deprecated column in a subsequent migration.

### Example B: Nginx Reverse Proxy Settings for SSE

```nginx
location / {
    proxy_pass http://langgraph_upstream;
    proxy_http_version 1.1;
    proxy_set_header Connection "";
    proxy_buffering off;
    proxy_cache off;
    proxy_read_timeout 300s;
    proxy_send_timeout 300s;
    add_header X-Accel-Buffering no;
}
```

### Example C: Offline Production Readiness Simulator

See [code/01_production_deployment.py](./code/01_production_deployment.py) for a runnable pure-Python implementation of decoupled liveness/readiness probes, `SIGTERM` draining, per-tenant token-bucket rate limiting, and canary rollout gating with automatic rollback detection.

## 11. Expected Output

> **Illustrative Expected Output:** Below is representative canary evaluation output from a CI/CD progressive delivery gate.

```text
Stage   5%: error_rate=0.40% p95=1820ms -> PASS (promote)
Stage  25%: error_rate=0.52% p95=1940ms -> PASS (promote)
Stage  50%: error_rate=3.10% p95=4200ms -> ROLLBACK (breached error_rate<=1.0% and p95<=2500ms)
```

Running `python code/01_production_deployment.py` executes offline assertions for probes, draining, rate limiting, and canary promotion/rollback decisions.

## 12. Real-World Applications

- **Zero-Downtime Enterprise SaaS Releases:** Promoting new graph releases multiple times daily via Argo Rollouts / Flagger with automatic canary rollbacks.
- **Multi-Tenant Quota Enforcement:** Giving Free tier 10 req/min and Enterprise tier 200 req/min while preserving global LLM RPM headroom.
- **Disaster Recovery Drills:** Quarterly PITR restoration tests proving RPO < 5 minutes and RTO < 30 minutes for customer conversation history.

## 13. Advantages & Limitations

### Advantages
- Prevents self-inflicted outages during deployments and database migrations.
- Contains blast radius of prompt, model, or tool regressions automatically.
- Keeps infrastructure fair and cost-predictable across tenants.

### Limitations
- **Long grace periods slow deploys:** A 300s `terminationGracePeriodSeconds` means pods with stuck runs take longer to terminate during rollouts.
- **Rate limiting trade-offs:** Global token buckets protect LLM quotas but must still account for variable **token** costs per run (consider dual request + token budgets for heavy agents).
- **Operational overhead of self-hosting:** Running HA Postgres, Redis Sentinel/Cluster, upgrades, and backups demands dedicated SRE maturity.

## 14. Common Mistakes & Troubleshooting

| Symptom | Root Cause | Fix |
| :--- | :--- | :--- |
| Cascade restart storm during brief DB blip | `livenessProbe` queries PostgreSQL | Keep `livenessProbe` local/lightweight (`/ok`); put DB/Redis checks on `readinessProbe`. |
| `502 Bad Gateway` during every deploy | Missing `preStop` sleep / pod killed before LB drained IP | Add `preStop: sleep 5`, `maxUnavailable: 0`, and flip readiness to `503` on `SIGTERM`. |
| Runs stuck `"running"` forever after crash | Hard `SIGKILL` before lease expiry or missing stall reaper | Set generous `terminationGracePeriodSeconds` and monitor stuck-run alerts. |
| One noisy tenant hits `429` globally for everyone | Shared global LLM key with no per-tenant limiter | Enforce per-tenant token buckets + queue fairness. |

## 15. Best Practices

1. **Always separate liveness (`/ok`) from readiness (`/ready`)**.
2. **Run DB migrations via an expand/contract pre-deploy job**, never inside every pod concurrently.
3. **Never deploy `:latest` tags**—pin immutable digests or semver tags for deterministic rollbacks.
4. **Enforce per-tenant rate limits AND per-run recursion/time limits** (`recursion_limit`, timeouts).
5. **Rehearse rollback and PITR restore before launch day**, not during your first P1 incident.

## 16. Comparison with Related Concepts

| Pattern | Downtime Risk | Rollback Speed | Complexity |
| :--- | :--- | :--- | :--- |
| **Recreate (kill all, start new)** | High | Slow | Very low |
| **Rolling Update + Probes/Drain** | Very low | Fast (previous ReplicaSet) | Low–Medium |
| **Canary Rollout + Metric Gates** | Minimal | Instant (weight → 0%) | Medium–High |

## 17. Key Takeaways

- Choose LangSmith Cloud, Hybrid/BYOC, or Self-Hosted based on data residency and SRE capacity.
- Decouple liveness from readiness, drain active runs gracefully on `SIGTERM`, and tune `terminationGracePeriodSeconds`.
- Use expand/contract migrations, canary rollout gates, and per-tenant token-bucket rate limits to deploy safely at scale.
- Disable proxy buffering (`proxy_buffering off`) and raise idle timeouts for SSE stability.

## 18. Interview Questions & Answers

**Q1: Why is it dangerous to make a Kubernetes `livenessProbe` query PostgreSQL directly?**
*A:* If PostgreSQL experiences a brief 10-second failover, every healthy API replica fails its liveness check and gets restarted simultaneously—creating a thundering-herd restart storm that prolongs the outage. Instead, `livenessProbe` should check only process health (`/ok`), while `readinessProbe` gates incoming traffic on DB/Redis health.

**Q2: Walk through what happens during a graceful `SIGTERM` shutdown of a LangGraph Server pod.**
*A:* First, a `preStop` delay lets load balancers remove the pod IP. Next, the server flips `draining=True` so readiness returns `503` and stops pulling new runs from Redis. It waits for in-flight runs/supersteps to finish or checkpoint cleanly, flushes telemetry spans, closes Postgres/Redis pools, and exits `0` before `terminationGracePeriodSeconds` expires.

**Q3: What is the expand/contract migration pattern, and why do rolling updates require it?**
*A:* During a rolling update, old and new container versions talk to the same Postgres database simultaneously. Expand/contract first adds backward-compatible columns/tables (expand), deploys code writing both formats, backfills data, and only removes legacy columns in a later release (contract) after zero old replicas remain.

**Q4: How does a token-bucket rate limiter behave compared to a strict fixed-window counter?**
*A:* A fixed-window counter allows boundary bursts (2× quota across a minute edge) and blocks all traffic sharply once hit. A token bucket smoothly refills tokens over time while permitting controlled short bursts up to `capacity`, returning accurate `Retry-After` delays when empty.

**Q5: When would a company choose LangSmith Hybrid (BYOC) over LangSmith Cloud?**
*A:* When compliance, privacy, or network-isolation rules require all conversation state, checkpoints, Postgres databases, and LLM traffic to remain inside the organization's own VPC, while still delegating control-plane deployment UX and upgrades to LangSmith.

## 19. Official Documentation & References

- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
