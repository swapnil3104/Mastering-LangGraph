"""Offline `.env` parser, secret redactor, and tier-aware config validator.

Runs completely offline using only the Python standard library (zero network
calls, API keys, Docker daemon, or `langgraph` installation required).
Models:
- Precedence-aware `.env` parsing (OS env > `.env` > defaults)
- `SecretValue` wrapper that redacts on `repr()` / `str()`
- Pattern-based log scrubbing (`sk-*`, `lsv2_*`, `Bearer *`)
- Strict `development` / `staging` / `production` validation rules
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Mapping

PLACEHOLDER_VALUES = frozenset({"", "replace-me", "changeme", "todo", "your-api-key", "example"})
VALID_TIERS = frozenset({"development", "staging", "production"})
VALID_LOG_LEVELS = frozenset({"DEBUG", "INFO", "WARNING", "ERROR"})
SECRET_LOG_PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9_-]{10,}"),
    re.compile(r"lsv2_[A-Za-z0-9_-]{10,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9._-]{10,}", re.IGNORECASE),
    re.compile(r"(postgresql://[^:/@\s]+:)([^@\s]+)(@)"),
)


class SecretValue:
    """Encapsulates sensitive strings so they never leak into logs or reprs."""

    def __init__(self, raw: str) -> None:
        self._raw = raw

    def get_secret_value(self) -> str:
        return self._raw

    def __repr__(self) -> str:
        return "SecretValue('***REDACTED***')"

    def __str__(self) -> str:
        return "***REDACTED***"


def redact_log_message(message: str) -> str:
    """Scrub common API key, bearer token, and DB password patterns from text."""
    cleaned = message
    for idx, pattern in enumerate(SECRET_LOG_PATTERNS):
        if idx == 3:
            cleaned = pattern.sub(r"\1***REDACTED***\3", cleaned)
        else:
            cleaned = pattern.sub("***REDACTED***", cleaned)
    return cleaned


def parse_dotenv(text: str) -> dict[str, str]:
    """Parse minimal `.env` syntax (comments, optional `export `, quoted values)."""
    parsed: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            raise ValueError(f"Malformed .env line (missing '='): {raw_line!r}")
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        parsed[key] = value
    return parsed


@dataclass(frozen=True)
class AppSettings:
    """Validated, redacted runtime configuration for a LangGraph Server."""

    environment: str
    log_level: str
    langsmith_tracing: bool
    langsmith_project: str
    openai_api_key: SecretValue
    langsmith_api_key: SecretValue | None
    postgres_uri: SecretValue | None
    redis_uri: SecretValue | None
    n_jobs_per_worker: int
    database_pool_max_size: int

    def public_summary(self) -> dict[str, object]:
        """Safe diagnostic snapshot with all secrets redacted."""
        return {
            "environment": self.environment,
            "log_level": self.log_level,
            "langsmith_tracing": self.langsmith_tracing,
            "langsmith_project": self.langsmith_project,
            "openai_api_key": str(self.openai_api_key),
            "langsmith_api_key": str(self.langsmith_api_key) if self.langsmith_api_key else None,
            "postgres_uri": str(self.postgres_uri) if self.postgres_uri else None,
            "redis_uri": str(self.redis_uri) if self.redis_uri else None,
            "n_jobs_per_worker": self.n_jobs_per_worker,
            "database_pool_max_size": self.database_pool_max_size,
        }


def _parse_bool(raw: str | None, default: bool) -> bool:
    if raw is None:
        return default
    lowered = raw.strip().lower()
    if lowered in {"1", "true", "yes", "on"}:
        return True
    if lowered in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"Invalid boolean value: {raw!r}")


def load_settings(
    os_env: Mapping[str, str],
    dotenv_text: str = "",
) -> AppSettings:
    """Merge `dotenv_text` under `os_env` (OS wins) and enforce tier rules."""
    merged = parse_dotenv(dotenv_text)
    merged.update(os_env)  # Explicit runtime env always takes precedence over .env.

    errors: list[str] = []
    env_tier = merged.get("ENVIRONMENT", "development").strip().lower()
    if env_tier not in VALID_TIERS:
        errors.append(f"ENVIRONMENT must be one of {sorted(VALID_TIERS)}, got {env_tier!r}.")

    log_level = merged.get("LOG_LEVEL", "INFO").strip().upper()
    if log_level not in VALID_LOG_LEVELS:
        errors.append(f"LOG_LEVEL must be one of {sorted(VALID_LOG_LEVELS)}, got {log_level!r}.")

    openai_raw = merged.get("OPENAI_API_KEY", "").strip()
    if not openai_raw or openai_raw.lower() in PLACEHOLDER_VALUES:
        errors.append("OPENAI_API_KEY is missing or still set to a placeholder.")

    langsmith_raw = merged.get("LANGSMITH_API_KEY", "").strip()
    if env_tier in {"staging", "production"} and (not langsmith_raw or langsmith_raw.lower() in PLACEHOLDER_VALUES):
        errors.append(f"LANGSMITH_API_KEY is required in '{env_tier}'.")

    project = merged.get("LANGSMITH_PROJECT", f"support-agent-{env_tier}").strip()
    if env_tier == "production" and "dev" in project.lower():
        errors.append(f"Production LANGSMITH_PROJECT must not point to a dev project: {project!r}.")

    tracing = _parse_bool(merged.get("LANGSMITH_TRACING"), default=True)
    if env_tier == "production" and not tracing:
        errors.append("LANGSMITH_TRACING must be enabled in production.")

    pg_raw = merged.get("POSTGRES_URI", "").strip()
    rd_raw = merged.get("REDIS_URI", "").strip()
    if env_tier in {"staging", "production"}:
        if "sslmode=require" not in pg_raw and "sslmode=verify-full" not in pg_raw:
            errors.append(f"{env_tier} POSTGRES_URI must enforce TLS (sslmode=require or verify-full).")
        if not rd_raw.startswith("rediss://"):
            errors.append(f"{env_tier} REDIS_URI must use TLS (rediss://).")
        if env_tier == "production" and log_level == "DEBUG":
            errors.append("LOG_LEVEL=DEBUG is forbidden in production.")

    n_jobs = int(merged.get("N_JOBS_PER_WORKER", "10"))
    pool_max = int(merged.get("DATABASE_POOL_MAX_SIZE", "20"))
    if n_jobs < 1 or n_jobs > 200:
        errors.append(f"N_JOBS_PER_WORKER out of range (1..200): {n_jobs}.")
    if pool_max < 1:
        errors.append(f"DATABASE_POOL_MAX_SIZE must be >= 1, got {pool_max}.")

    if errors:
        raise ValueError("Configuration validation failed:\n  - " + "\n  - ".join(errors))

    return AppSettings(
        environment=env_tier,
        log_level=log_level,
        langsmith_tracing=tracing,
        langsmith_project=project,
        openai_api_key=SecretValue(openai_raw),
        langsmith_api_key=SecretValue(langsmith_raw) if langsmith_raw else None,
        postgres_uri=SecretValue(pg_raw) if pg_raw else None,
        redis_uri=SecretValue(rd_raw) if rd_raw else None,
        n_jobs_per_worker=n_jobs,
        database_pool_max_size=pool_max,
    )


def _run_demo() -> None:
    sample_dotenv = """
    # Local defaults
    ENVIRONMENT=development
    LOG_LEVEL=DEBUG
    export LANGSMITH_PROJECT="support-agent-dev"
    OPENAI_API_KEY=sk-localtestkey123456
    """
    dev_settings = load_settings(os_env={"LOG_LEVEL": "INFO"}, dotenv_text=sample_dotenv)
    # OS env overrides .env
    assert dev_settings.log_level == "INFO"
    assert "sk-localtestkey" not in repr(dev_settings)
    assert dev_settings.public_summary()["openai_api_key"] == "***REDACTED***"

    # Strict production config passes
    prod_settings = load_settings(
        os_env={
            "ENVIRONMENT": "production",
            "LOG_LEVEL": "INFO",
            "LANGSMITH_TRACING": "true",
            "LANGSMITH_PROJECT": "support-agent-prod",
            "LANGSMITH_API_KEY": "lsv2_prodkey987654321",
            "OPENAI_API_KEY": "sk-prodkey987654321",
            "POSTGRES_URI": "postgresql://app:s3cr3tPass@db.internal:5432/lg?sslmode=require",
            "REDIS_URI": "rediss://cache.internal:6380",
            "N_JOBS_PER_WORKER": "15",
            "DATABASE_POOL_MAX_SIZE": "25",
        }
    )
    assert prod_settings.environment == "production"
    assert prod_settings.n_jobs_per_worker == 15
    assert "s3cr3tPass" not in str(prod_settings.public_summary())

    # Unsafe production config rejected with all errors reported together
    try:
        load_settings(
            os_env={
                "ENVIRONMENT": "production",
                "LOG_LEVEL": "DEBUG",
                "LANGSMITH_TRACING": "false",
                "LANGSMITH_PROJECT": "support-agent-dev",
                "OPENAI_API_KEY": "replace-me",
                "POSTGRES_URI": "postgresql://u:p@db:5432/lg?sslmode=disable",
                "REDIS_URI": "redis://cache:6379",
            }
        )
    except ValueError as exc:
        msg = str(exc)
        for token in ("OPENAI_API_KEY", "LANGSMITH_API_KEY", "sslmode=require", "rediss://", "DEBUG"):
            assert token in msg, f"Expected {token!r} in error message: {msg}"
    else:
        raise AssertionError("Expected ValueError for unsafe production config")

    # Log redaction scrubs keys, bearer tokens, and DB passwords
    raw_log = (
        "Failed calling with sk-abcDEF123456, lsv2_xyz987654321, "
        "Bearer eyJhbGciOiJIUzI1NiJ9 and postgresql://app:mySecretPwd@db:5432/lg"
    )
    scrubbed = redact_log_message(raw_log)
    for leaked in ("sk-abcDEF123456", "lsv2_xyz987654321", "eyJhbGciOiJIUzI1NiJ9", "mySecretPwd"):
        assert leaked not in scrubbed
    assert "postgresql://app:***REDACTED***@db:5432/lg" in scrubbed

    print("Redacted Production Summary:")
    for k, v in prod_settings.public_summary().items():
        print(f"  {k}: {v}")
    print("\nScrubbed log line:")
    print(" ", scrubbed)
    print("All assertions passed!")


if __name__ == "__main__":
    _run_demo()
