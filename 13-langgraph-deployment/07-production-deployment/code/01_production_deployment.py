"""Offline simulator of production deployment controls for LangGraph Server.

Runs completely offline using only the Python standard library (zero network
calls, API keys, Docker daemon, or `langgraph` installation required).
Models:
- Decoupled liveness (`/ok`) vs. readiness (`/ready`) probes
- Graceful `SIGTERM` draining state machine
- Per-tenant token-bucket rate limiter with `Retry-After` computation
- Progressive canary rollout gate (`5% -> 25% -> 50% -> 100%`) with auto-rollback
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math


@dataclass
class ReplicaHealth:
    """Tracks probe health and graceful shutdown state for one server replica."""

    db_healthy: bool = True
    redis_healthy: bool = True
    migrations_complete: bool = True
    draining: bool = False
    active_runs: int = 0
    accepting_new_runs: bool = True

    def liveness(self) -> tuple[int, dict[str, object]]:
        """Process-only liveness probe (`/ok`). Never fails on transient DB blips."""
        return 200, {"ok": True}

    def readiness(self) -> tuple[int, dict[str, object]]:
        """Traffic gate (`/ready`) combining dependencies, migrations, and drain state."""
        checks = {
            "db": self.db_healthy,
            "redis": self.redis_healthy,
            "migrations": self.migrations_complete,
            "not_draining": not self.draining,
        }
        ready = all(checks.values())
        return (200 if ready else 503), {"ready": ready, "checks": checks}

    def begin_sigterm_drain(self) -> None:
        """Stop accepting new work and fail readiness immediately."""
        self.draining = True
        self.accepting_new_runs = False

    def can_exit_cleanly(self) -> bool:
        return self.draining and self.active_runs == 0


@dataclass
class _Bucket:
    tokens: float
    last_refill: float


class TenantTokenBucketLimiter:
    """Deterministic per-tenant token bucket using caller-supplied clock `now`."""

    def __init__(self, *, capacity: float, refill_per_second: float) -> None:
        if capacity <= 0 or refill_per_second <= 0:
            raise ValueError("capacity and refill_per_second must be positive")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self._buckets: dict[str, _Bucket] = {}

    def allow(self, tenant_id: str, *, now: float, cost: float = 1.0) -> tuple[bool, float]:
        """Return `(allowed, retry_after_seconds)` for a tenant request."""
        bucket = self._buckets.get(tenant_id)
        if bucket is None:
            bucket = _Bucket(tokens=self.capacity, last_refill=now)
            self._buckets[tenant_id] = bucket
        else:
            elapsed = max(0.0, now - bucket.last_refill)
            bucket.tokens = min(self.capacity, bucket.tokens + elapsed * self.refill_per_second)
            bucket.last_refill = now

        if bucket.tokens >= cost:
            bucket.tokens -= cost
            return True, 0.0
        deficit = cost - bucket.tokens
        retry_after = math.ceil((deficit / self.refill_per_second) * 100) / 100
        return False, retry_after


@dataclass(frozen=True)
class CanaryMetrics:
    """Observed metrics at one canary traffic stage."""

    stage_pct: int
    error_rate: float  # 0.0..1.0
    p95_latency_ms: float


@dataclass(frozen=True)
class RolloutDecision:
    """Result of evaluating a canary sequence against SLO gates."""

    outcome: str  # "promote" | "rollback"
    final_stage_pct: int
    reason: str
    stage_log: list[str] = field(default_factory=list)


def evaluate_canary_rollout(
    stages: list[CanaryMetrics],
    *,
    max_error_rate: float = 0.01,
    max_p95_ms: float = 2500.0,
) -> RolloutDecision:
    """Evaluate progressive canary stages and halt immediately on SLO breach."""
    log: list[str] = []
    for m in stages:
        breaches: list[str] = []
        if m.error_rate > max_error_rate:
            breaches.append(f"error_rate={m.error_rate:.2%}>{max_error_rate:.2%}")
        if m.p95_latency_ms > max_p95_ms:
            breaches.append(f"p95={m.p95_latency_ms:.0f}ms>{max_p95_ms:.0f}ms")
        if breaches:
            reason = ", ".join(breaches)
            log.append(f"Stage {m.stage_pct:3d}%: ROLLBACK ({reason})")
            return RolloutDecision("rollback", m.stage_pct, reason, log)
        log.append(f"Stage {m.stage_pct:3d}%: PASS (error={m.error_rate:.2%}, p95={m.p95_latency_ms:.0f}ms)")
    last_stage = stages[-1].stage_pct if stages else 0
    return RolloutDecision("promote", last_stage, "all stages within SLO", log)


def _run_demo() -> None:
    # 1. Decoupled probes + SIGTERM drain
    replica = ReplicaHealth(active_runs=2)
    assert replica.readiness()[0] == 200

    # Transient DB blip fails readiness but NEVER liveness (prevents restart storms)
    replica.db_healthy = False
    assert replica.liveness()[0] == 200
    assert replica.readiness()[0] == 503
    replica.db_healthy = True
    assert replica.readiness()[0] == 200

    replica.begin_sigterm_drain()
    assert replica.readiness()[0] == 503
    assert not replica.accepting_new_runs
    assert not replica.can_exit_cleanly()
    replica.active_runs = 0
    assert replica.can_exit_cleanly()

    # 2. Per-tenant token bucket rate limiting (tenant isolation!)
    limiter = TenantTokenBucketLimiter(capacity=2.0, refill_per_second=1.0)
    assert limiter.allow("acme", now=0.0) == (True, 0.0)
    assert limiter.allow("acme", now=0.0) == (True, 0.0)
    allowed, retry_after = limiter.allow("acme", now=0.0)
    assert not allowed and retry_after == 1.0
    # Other tenant unaffected by acme's burst
    assert limiter.allow("globex", now=0.0) == (True, 0.0)
    # After 1 second, acme refills 1 token
    assert limiter.allow("acme", now=1.0) == (True, 0.0)

    # 3. Canary rollout gate
    bad_release = evaluate_canary_rollout(
        [
            CanaryMetrics(stage_pct=5, error_rate=0.004, p95_latency_ms=1820),
            CanaryMetrics(stage_pct=25, error_rate=0.005, p95_latency_ms=1940),
            CanaryMetrics(stage_pct=50, error_rate=0.031, p95_latency_ms=4200),
            CanaryMetrics(stage_pct=100, error_rate=0.035, p95_latency_ms=4500),
        ]
    )
    assert bad_release.outcome == "rollback" and bad_release.final_stage_pct == 50

    good_release = evaluate_canary_rollout(
        [
            CanaryMetrics(stage_pct=5, error_rate=0.002, p95_latency_ms=1600),
            CanaryMetrics(stage_pct=25, error_rate=0.003, p95_latency_ms=1750),
            CanaryMetrics(stage_pct=50, error_rate=0.004, p95_latency_ms=1880),
            CanaryMetrics(stage_pct=100, error_rate=0.004, p95_latency_ms=1900),
        ]
    )
    assert good_release.outcome == "promote" and good_release.final_stage_pct == 100

    print("Canary Rollout (Bad Release):")
    for line in bad_release.stage_log:
        print(" ", line)
    print("\nCanary Rollout (Good Release):")
    for line in good_release.stage_log:
        print(" ", line)
    print("\nRate limit check: acme burst blocked (retry_after=1.0s), globex unaffected.")
    print("Graceful SIGTERM drain verified.")
    print("All assertions passed!")


if __name__ == "__main__":
    _run_demo()
