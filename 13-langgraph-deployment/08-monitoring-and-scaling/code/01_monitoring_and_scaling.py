"""Offline capacity planning, SLO error-budget, and autoscaling simulator.

Runs completely offline using only the Python standard library (zero network
calls, API keys, Docker daemon, or `langgraph` installation required).
Models:
- Little's Law worker sizing (`L = lambda * W`)
- PostgreSQL connection-pool safety guard
- SLO error budget & multi-window burn-rate alerting
- Queue-depth autoscaler with scale-down cooldown & max-replica cap
- Low-cardinality Prometheus label check + structured JSON log formatter
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import math

FORBIDDEN_METRIC_LABELS = frozenset({"user_id", "thread_id", "run_id", "email", "request_id"})


def estimate_replicas_littles_law(
    arrival_rate_rps: float,
    avg_run_duration_s: float,
    *,
    jobs_per_worker: int = 10,
    headroom_factor: float = 1.25,
) -> tuple[float, int]:
    """Return `(expected_concurrent_runs, recommended_replicas)` via Little's Law."""
    if arrival_rate_rps < 0 or avg_run_duration_s <= 0 or jobs_per_worker <= 0 or headroom_factor < 1.0:
        raise ValueError("Invalid capacity planning inputs")
    concurrent = arrival_rate_rps * avg_run_duration_s
    replicas = max(1, math.ceil((concurrent * headroom_factor) / jobs_per_worker))
    return concurrent, replicas


def check_postgres_pool_headroom(
    *,
    max_replicas: int,
    pool_max_per_replica: int,
    pg_max_connections: int,
    reserved_connections: int = 20,
    use_pgbouncer: bool = False,
) -> dict[str, object]:
    """Verify scaled replicas will not exhaust PostgreSQL `max_connections`."""
    usable = max(0, pg_max_connections - reserved_connections)
    required = max_replicas * pool_max_per_replica
    if use_pgbouncer:
        # With transaction pooling, backend connections are capped centrally by PgBouncer.
        return {"safe": True, "mode": "pgbouncer", "client_pools": required, "pg_usable": usable}
    return {
        "safe": required <= usable,
        "mode": "direct",
        "required_connections": required,
        "pg_usable": usable,
    }


@dataclass(frozen=True)
class BurnRateAssessment:
    """SLO error-budget burn-rate evaluation."""

    error_budget: float
    burn_rate: float
    severity: str  # "ok" | "ticket" | "page"


def evaluate_slo_burn_rate(
    *,
    slo_target: float,
    long_window_error_rate: float,
    short_window_error_rate: float,
) -> BurnRateAssessment:
    """Multi-window burn-rate check (`14.4x` -> page, `6x` -> ticket)."""
    if not (0.0 < slo_target < 1.0):
        raise ValueError("slo_target must be strictly between 0 and 1")
    budget = 1.0 - slo_target
    long_burn = long_window_error_rate / budget
    short_burn = short_window_error_rate / budget
    effective = min(long_burn, short_burn)

    if long_burn >= 14.4 and short_burn >= 14.4:
        severity = "page"
    elif long_burn >= 6.0 and short_burn >= 6.0:
        severity = "ticket"
    else:
        severity = "ok"
    return BurnRateAssessment(error_budget=budget, burn_rate=round(effective, 2), severity=severity)


def decide_autoscaler_replicas(
    *,
    current_replicas: int,
    pending_runs: int,
    jobs_per_worker: int = 10,
    min_replicas: int = 2,
    max_replicas: int = 16,
    seconds_since_last_scale_down: int = 0,
    scale_down_cooldown_s: int = 300,
) -> tuple[int, str]:
    """Compute target replicas from queue depth while preventing scale-down thrashing."""
    target = math.ceil(pending_runs / jobs_per_worker) if pending_runs > 0 else min_replicas
    clamped = max(min_replicas, min(max_replicas, target))

    if clamped > current_replicas:
        return clamped, "scale_up"
    if clamped < current_replicas:
        if seconds_since_last_scale_down < scale_down_cooldown_s:
            return current_replicas, "hold_cooldown"
        return clamped, "scale_down"
    return current_replicas, "steady"


def validate_metric_labels(labels: list[str]) -> None:
    """Reject high-cardinality labels that belong in logs/traces instead of Prometheus."""
    bad = sorted(set(labels) & FORBIDDEN_METRIC_LABELS)
    if bad:
        raise ValueError(f"High-cardinality labels forbidden in Prometheus metrics: {bad}")


def format_structured_log(
    event: str,
    *,
    thread_id: str,
    run_id: str,
    assistant_id: str,
    tenant_id: str,
    latency_ms: float,
    status: str,
) -> str:
    """Produce a single-line JSON log correlating operational events with traces."""
    return json.dumps(
        {
            "ts": datetime.now(timezone.utc).isoformat(),
            "event": event,
            "thread_id": thread_id,
            "run_id": run_id,
            "assistant_id": assistant_id,
            "tenant_id": tenant_id,
            "latency_ms": round(latency_ms, 2),
            "status": status,
        },
        separators=(",", ":"),
    )


def _run_demo() -> None:
    # 1. Little's Law capacity planning
    concurrent, recommended = estimate_replicas_littles_law(
        arrival_rate_rps=6.0,
        avg_run_duration_s=5.0,
        jobs_per_worker=10,
        headroom_factor=1.25,
    )
    assert concurrent == 30.0 and recommended == 4

    # 2. Postgres connection pool guard
    safe_pool = check_postgres_pool_headroom(max_replicas=8, pool_max_per_replica=15, pg_max_connections=150)
    unsafe_pool = check_postgres_pool_headroom(max_replicas=12, pool_max_per_replica=20, pg_max_connections=150)
    pooled = check_postgres_pool_headroom(
        max_replicas=20, pool_max_per_replica=20, pg_max_connections=150, use_pgbouncer=True
    )
    assert safe_pool["safe"] is True
    assert unsafe_pool["safe"] is False
    assert pooled["safe"] is True

    # 3. SLO burn-rate alerts
    ok = evaluate_slo_burn_rate(slo_target=0.995, long_window_error_rate=0.004, short_window_error_rate=0.005)
    ticket = evaluate_slo_burn_rate(slo_target=0.995, long_window_error_rate=0.04, short_window_error_rate=0.05)
    page = evaluate_slo_burn_rate(slo_target=0.995, long_window_error_rate=0.08, short_window_error_rate=0.09)
    assert ok.severity == "ok"
    assert ticket.severity == "ticket" and ticket.burn_rate == 8.0
    assert page.severity == "page"

    # 4. Queue-depth autoscaler with cooldown hysteresis
    assert decide_autoscaler_replicas(current_replicas=3, pending_runs=55) == (6, "scale_up")
    assert decide_autoscaler_replicas(current_replicas=6, pending_runs=200, max_replicas=16) == (16, "scale_up")
    assert decide_autoscaler_replicas(
        current_replicas=8, pending_runs=10, seconds_since_last_scale_down=90, scale_down_cooldown_s=300
    ) == (8, "hold_cooldown")
    assert decide_autoscaler_replicas(
        current_replicas=8, pending_runs=10, seconds_since_last_scale_down=360, scale_down_cooldown_s=300
    ) == (2, "scale_down")

    # 5. Metric label cardinality check + JSON log format
    validate_metric_labels(["graph_id", "assistant_id", "status"])
    try:
        validate_metric_labels(["graph_id", "thread_id"])
    except ValueError:
        pass
    else:
        raise AssertionError("Expected ValueError for high-cardinality metric label 'thread_id'")

    log_line = format_structured_log(
        "run_completed",
        thread_id="thr-001",
        run_id="run-042",
        assistant_id="support_agent",
        tenant_id="acme",
        latency_ms=1842.6,
        status="success",
    )
    decoded = json.loads(log_line)
    assert decoded["run_id"] == "run-042" and decoded["status"] == "success"

    print(f"Little's Law: concurrent={concurrent}, recommended_replicas={recommended}")
    print(f"Postgres pools: safe={safe_pool['safe']}, unsafe={unsafe_pool['safe']}, pgbouncer={pooled['safe']}")
    print(f"SLO burn rates: ok={ok.severity}, ticket={ticket.severity} ({ticket.burn_rate}x), page={page.severity}")
    print(f"Structured log: {log_line}")
    print("All assertions passed!")


if __name__ == "__main__":
    _run_demo()
