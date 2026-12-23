# Notes — Environment Configuration

> Module: **13 — LangGraph Deployment** | Lesson: **06**

---

## 1. Introduction

An agent that reads `os.getenv("OPENAI_API_KEY")` lazily inside a tool node fails only *after* a real user hits that branch—potentially hours after deployment. Worse, logging raw config dicts or pushing a `.env` file to Git instantly exposes paid LLM credentials and database passwords. **Environment Configuration** applies Twelve-Factor discipline so every environment (`development`, `staging`, `production`) is strictly typed, validated at boot, and redacted everywhere it is printed.

## 2. What Is the Concept?

Environment configuration is the layer that loads, validates, types, and protects runtime variables injected into LangGraph Server:

- **Non-sensitive configuration:** `ENVIRONMENT`, `LOG_LEVEL`, `LANGSMITH_PROJECT`, `N_JOBS_PER_WORKER`, `DATABASE_POOL_MAX_SIZE`, `MODEL_NAME`, feature flags.
- **Secrets:** `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `LANGSMITH_API_KEY`, `POSTGRES_URI` (contains password), `REDIS_URI` (contains auth token), `JWT_SIGNING_KEY`.

In local development, variables typically come from `.env` (referenced by `langgraph.json` `"env": ".env"`). In production, they are injected by a secret manager (AWS Secrets Manager, GCP Secret Manager, Azure Key Vault, HashiCorp Vault, or LangSmith Deployment's encrypted environment store).

## 3. Why It Is Important

- **Fail-fast reliability:** Invalid or missing settings crash the container cleanly during boot/readiness instead of causing cryptic 500s on live user traffic.
- **Security & compliance:** Enforcing redaction, `.gitignore`/`.dockerignore`, and TLS URIs (`sslmode=require`, `rediss://`) prevents accidental data breaches.
- **Environment isolation:** Prevents staging evals from polluting production LangSmith projects or mutating production PostgreSQL tables.
- **Zero-downtime secret rotation:** Supporting dual active keys / external secret sync lets teams rotate leaked or expiring credentials without outages.

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **Precedence Hierarchy** | Order resolving conflicts: CLI/OS runtime env > container `env_file` > `.env` > code defaults (never hardcode secrets as defaults). |
| **Fail-Fast Validation** | Parsing and asserting all required settings at startup before opening the HTTP listener. |
| **Secret Redaction** | Wrapping sensitive values so `str()`/`repr()`/JSON serializers always output `"***REDACTED***"`. |
| **`.env.example`** | Committed template documenting every required variable name with fake placeholder descriptions (zero real secrets). |
| **Tier Validation** | Stricter checks enabled in `staging`/`production` (e.g., HTTPS webhooks, TLS DB URIs, mandatory tracing, no debug mode). |
| **Dual-Key Rotation** | Accepting both `PRIMARY` and `SECONDARY` verification keys briefly while clients migrate to the newly rotated key. |

## 5. How It Works Internally

1. **Bootstrap Loading:** `langgraph dev` and `langgraph up` read the file referenced in `langgraph.json`'s `"env"` field and inject key-value pairs into the process environment. In production Kubernetes/Cloud deployments, the platform injects environment variables directly from encrypted secrets—so graph code must **never** assume a `.env` file exists on disk.
2. **Typed Settings Parsing:** On module import or server startup lifespan, a settings loader (`pydantic-settings` or a typed dataclass) coerces strings into `int`, `bool`, `Literal`, and `SecretStr` values.
3. **Cross-Field & Tier Assertions:** Validators check invariants (e.g., `pool_min <= pool_max`, production forbids `sslmode=disable`, `redis://` plaintext, `DEBUG=true`, or placeholder values like `"changeme"`).
4. **Redacted Telemetry:** Structured loggers and error reporters scrub known secret keys and token prefixes (`sk-`, `lsv2_`, `ghp_`, `Bearer `) before emitting logs.

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    SM["Secret Manager / Encrypted Env Store"] --> RT["Container Runtime Env"]
    ENVF[".env (local dev only, gitignored)"] -. "langgraph dev / up" .-> RT
    EX[".env.example (committed contract)"] -. "CI key parity check" .-> SM
    RT --> PARSE["Typed Config Loader + Secret Redaction"]
    PARSE --> GATE{"Tier Validator (dev / staging / prod)"}
    GATE -- "Invalid / Unsafe" --> FAIL["Exit non-zero (fail fast before traffic)"]
    GATE -- "Valid" --> APP["LangGraph Server & Workers"]
```

## 7. Important APIs, Classes, Methods & Parameters

### Standard LangGraph / LangSmith Environment Variables

| Variable | Tier | Example | Purpose |
| :--- | :--- | :--- | :--- |
| `LANGSMITH_TRACING` | All | `"true"` | Enables LangSmith tracing (replaces legacy `LANGCHAIN_TRACING_V2`). |
| `LANGSMITH_API_KEY` | Staging/Prod | `Secret` | Auth key for LangSmith tracing & deployments (replaces `LANGCHAIN_API_KEY`). |
| `LANGSMITH_PROJECT` | All | `"support-agent-prod"` | Isolates traces per app and environment (replaces `LANGCHAIN_PROJECT`). |
| `LANGSMITH_ENDPOINT` | Optional | `"https://api.smith.langchain.com"` | Override for EU region or self-hosted LangSmith. |
| `POSTGRES_URI` | Staging/Prod | `postgresql://...?sslmode=require` | Durable checkpointer + store DB connection string. |
| `REDIS_URI` | Staging/Prod | `rediss://...` | Task queue + pub/sub broker (use TLS `rediss://` in prod). |
| `N_JOBS_PER_WORKER` | Prod | `"10"` | Max concurrent runs per worker process. |
| `DATABASE_POOL_MAX_SIZE` | Prod | `"20"` | Upper bound on pooled Postgres connections per replica. |
| `LOG_LEVEL` | All | `"INFO"` | Structured logger threshold (`DEBUG` disallowed in prod). |
| `ALLOW_BLOCKING` | Dev only | `"false"` | Never enable blocking tolerance blindly in prod. |

## 8. Syntax & Code Explanations

### Secret-Safe Settings with `pydantic-settings` (Real-World Pattern)

```python
from typing import Literal
from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    environment: Literal["development", "staging", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    openai_api_key: SecretStr
    langsmith_api_key: SecretStr | None = None
    langsmith_tracing: bool = True
    langsmith_project: str = "support-agent-dev"
    postgres_uri: SecretStr | None = None
    redis_uri: SecretStr | None = None
    n_jobs_per_worker: int = Field(default=10, ge=1, le=200)

    @model_validator(mode="after")
    def validate_prod_safety(self) -> "Settings":
        if self.environment == "production":
            if self.log_level == "DEBUG":
                raise ValueError("LOG_LEVEL=DEBUG is forbidden in production.")
            if not self.langsmith_api_key:
                raise ValueError("LANGSMITH_API_KEY is required in production.")
            if not self.postgres_uri or "sslmode=require" not in self.postgres_uri.get_secret_value():
                raise ValueError("Production POSTGRES_URI must enforce sslmode=require.")
            if not self.redis_uri or not self.redis_uri.get_secret_value().startswith("rediss://"):
                raise ValueError("Production REDIS_URI must use TLS (rediss://).")
        return self
```

## 9. Step-by-Step Implementation

1. **Commit `.env.example`** listing every required variable (with empty or obvious placeholder comments).
2. **Add `.env`, `.env.*` (except `.env.example`)** to both `.gitignore` and `.dockerignore`.
3. **Replace legacy `LANGCHAIN_*` env vars** with `LANGSMITH_*` across configs and CI templates.
4. **Instantiate settings once at startup**—never call `load_dotenv()` inside graph nodes.
5. **Run a CI drift check** verifying every variable referenced in code exists in `.env.example`.
6. **Enable secret scanning** (e.g., GitHub Secret Scanning / `gitleaks`) on every commit and PR.

## 10. Practical Examples

### Example A: `.env.example` Template

```text
ENVIRONMENT=development
LOG_LEVEL=INFO
MODEL_NAME=gpt-4o-mini

# Observability (LangSmith)
LANGSMITH_TRACING=true
LANGSMITH_PROJECT=support-agent-dev
LANGSMITH_API_KEY=replace-me

# Providers
OPENAI_API_KEY=replace-me

# Infrastructure (required in staging/production)
POSTGRES_URI=postgresql://postgres:replace-me@localhost:5432/langgraph?sslmode=disable
REDIS_URI=redis://localhost:6379
N_JOBS_PER_WORKER=10
DATABASE_POOL_MAX_SIZE=20
```

### Example B: Secret-Scrubbing Log Filter

```python
import re

SECRET_PATTERNS = [
    re.compile(r"(sk-[A-Za-z0-9_-]{12,})"),
    re.compile(r"(lsv2_[A-Za-z0-9_-]{12,})"),
    re.compile(r"(Bearer\s+[A-Za-z0-9._-]{12,})", re.IGNORECASE),
]


def redact_text(message: str) -> str:
    cleaned = message
    for pattern in SECRET_PATTERNS:
        cleaned = pattern.sub("***REDACTED***", cleaned)
    return cleaned
```

### Example C: Offline Config Parser, Redactor & Tier Validator

See [code/01_environment_configuration.py](./code/01_environment_configuration.py) for a runnable pure-Python `.env` parser, `SecretValue` wrapper, log redactor, and tier validator (`development`, `staging`, `production`) with full assertions.

## 11. Expected Output

> **Illustrative Expected Output:** Below is representative startup output when validation fails fast in production.

```text
ERROR: Config validation failed for environment='production':
  - Production POSTGRES_URI must enforce TLS (sslmode=require).
  - Production REDIS_URI must use TLS (rediss://).
  - Secret 'OPENAI_API_KEY' still holds a placeholder value.
Process exiting with status 1 before accepting traffic.
```

Running `python code/01_environment_configuration.py` executes all offline parsing, redaction, and tier validation assertions cleanly.

## 12. Real-World Applications

- **Regulated Healthcare / FinTech Agents:** Enforcing `sslmode=require`, `rediss://`, regional `LANGSMITH_ENDPOINT`, and automatic PII/secret scrubbing in logs before passing SOC 2 / HIPAA audits.
- **Multi-Region Deployments:** Parameterizing EU vs. US data residency endpoints via environment configuration rather than forked branches.
- **Zero-Downtime Key Rotation:** Rotating JWT signing keys and LLM provider API keys across rolling restarts without dropping in-flight runs.

## 13. Advantages & Limitations

### Advantages
- Eliminates silent misconfiguration bugs that surface hours after deploy.
- Makes logs, error alerts, and trace metadata safe to share during incident debugging.
- Guarantees identical config validation across local, CI, staging, and prod.

### Limitations
- **Env var restarts:** Standard environment variables are read at process start; rotating a secret injected purely as an env var typically requires a rolling restart unless the app polls a secret manager SDK directly.
- **No runtime tenant secrets:** Per-customer dynamic credentials should live in a dedicated encrypted vault keyed by `tenant_id`, not thousands of container env vars.

## 14. Common Mistakes & Troubleshooting

| Symptom | Root Cause | Fix |
| :--- | :--- | :--- |
| Traces sent to `"default"` project | Typo or legacy `LANGCHAIN_PROJECT` vs. `LANGSMITH_PROJECT` mismatch | Standardize on `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`. |
| Production DB connects unencrypted | Copied `?sslmode=disable` from local Compose | Enforce `sslmode=require` (or `verify-full`) in tier validator. |
| API key leaked in exception traceback | Printing full config dict or URI in startup error message | Wrap secrets in `SecretStr` / `SecretValue` and sanitize exception messages. |
| `load_dotenv()` overrides prod env | Calling `load_dotenv(override=True)` inside app code | Never call `load_dotenv()` in server modules; let the runtime inject env vars. |
| Placeholder `"changeme"` passes check | Only checked `if key in os.environ` (non-empty) | Explicitly reject known placeholder values in staging/prod validators. |

## 15. Best Practices

1. **Validate early, fail loud:** Refuse to bind port `8000` if any required variable or invariant fails.
2. **Always mask secrets in `repr()`, logs, and error messages** using `SecretStr` + pattern scrubbing.
3. **Use separate LangSmith projects and DBs** for `dev`, `staging`, and `prod`—never share keys across tiers.
4. **Enforce TLS everywhere outside localhost** (`sslmode=require`, `rediss://`, `https://` webhooks).
5. **Document every variable in `.env.example`** and automate key-parity checks in CI.

## 16. Comparison with Related Concepts

| Mechanism | Best For | Secret Rotation | Git Safety |
| :--- | :--- | :--- | :--- |
| **`.env` file (local)** | Local `langgraph dev` / `up` | Manual edit | Must be gitignored |
| **Cloud Secret Manager** | Production keys & DB URIs | Automated / audited | Never in Git |
| **Assistant `context`** | Non-secret persona/prompt settings | Instant via API version | DB-versioned |

## 17. Key Takeaways

- Separate **config** (safe to view/log) from **secrets** (redacted everywhere, stored in secret managers).
- Validate environment variables with strict tier rules at boot—reject placeholders, debug mode, and non-TLS URIs in production.
- Standardize on `LANGSMITH_*` variables instead of legacy `LANGCHAIN_*` names.
- Never bake `.env` into Docker images or call `load_dotenv(override=True)` inside graph code.

## 18. Interview Questions & Answers

**Q1: What is the difference between configuration and secrets, and why does it matter for LangGraph deployments?**
*A:* Configuration controls non-sensitive behavior (log level, `N_JOBS_PER_WORKER`, project name, model tier) and can safely appear in version control or logs. Secrets (API keys, DB passwords, signing keys) grant access to billable or sensitive systems and must be encrypted, redacted from logs/tracebacks, and never stored in Git, Docker layers, or assistant JSON.

**Q2: Why should you never call `load_dotenv(override=True)` inside a production graph module?**
*A:* `override=True` allows a stale local `.env` file (if accidentally present in a workspace or container) to silently overwrite authoritative environment variables injected by Kubernetes or the cloud secret manager.

**Q3: How do you safely rotate a JWT signing key or API key with zero downtime?**
*A:* Use dual-key overlap: add the new key alongside the old one (e.g., `JWT_VERIFY_KEYS=[new, old]`), update issuers to sign with the new key, wait longer than the max token TTL, then remove the old key in a follow-up deploy.

**Q4: Why isn't checking `bool(os.getenv("OPENAI_API_KEY"))` sufficient for production validation?**
*A:* Empty checks miss placeholder strings (`"replace-me"`, `"changeme"`), malformed URIs, missing TLS flags (`sslmode=disable`, `redis://`), and unsafe cross-field combinations (like `LOG_LEVEL=DEBUG` in production).

**Q5: Which environment variables replaced legacy `LANGCHAIN_TRACING_V2` and `LANGCHAIN_API_KEY`?**
*A:* Current LangSmith/LangGraph setups standardize on `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`, and `LANGSMITH_ENDPOINT`.

## 19. Official Documentation & References

- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server)
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability)
- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
