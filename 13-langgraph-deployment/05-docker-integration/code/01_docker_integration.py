"""Offline Dockerfile & Docker Compose generator and security linter for LangGraph.

Runs completely offline using only the Python standard library (zero network
calls, API keys, Docker daemon, or `langgraph` installation required).
Models:
- Hardened multi-stage Dockerfile generation for `wolfi` / `bookworm` distros
- Docker Compose config modeling (`langgraph-api`, `pgvector`, `redis`)
- Security & reliability linting (unpinned tags, `.env` leak, root user, missing healthchecks)
"""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Any

IMAGE_TAG_RE = re.compile(r"^[^:\s]+:(?P<tag>[^:\s]+)$")


@dataclass
class LintReport:
    """Findings produced by auditing Dockerfile / Compose definitions."""

    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not self.errors


def generate_dockerfile(
    *,
    python_version: str = "3.12",
    image_distro: str = "wolfi",
    os_packages: list[str] | None = None,
    port: int = 8000,
) -> str:
    """Generate a hardened multi-stage Dockerfile snippet for a LangGraph service."""
    if image_distro not in {"wolfi", "bookworm", "debian"}:
        raise ValueError(f"Unsupported image_distro: {image_distro!r}")
    pkgs = os_packages or []
    pkg_install = ""
    if pkgs:
        joined = " ".join(pkgs)
        if image_distro == "wolfi":
            pkg_install = f"RUN apk add --no-cache {joined}\n"
        else:
            pkg_install = f"RUN apt-get update && apt-get install -y --no-install-recommends {joined} && rm -rf /var/lib/apt/lists/*\n"

    return (
        f"FROM python:{python_version}-slim AS builder\n"
        "WORKDIR /build\n"
        "COPY pyproject.toml ./\n"
        "RUN pip install --no-cache-dir --prefix=/install .\n"
        "\n"
        f"FROM langchain/langgraph-api:{python_version}-{image_distro} AS runtime\n"
        "USER root\n"
        f"{pkg_install}"
        "COPY --from=builder /install /usr/local\n"
        "WORKDIR /app\n"
        "COPY --chown=1001:1001 src ./src\n"
        "USER 1001\n"
        f"EXPOSE {port}\n"
        f'HEALTHCHECK --interval=10s --timeout=5s --retries=5 CMD python -c "import urllib.request; urllib.request.urlopen(\'http://127.0.0.1:{port}/ok\')"\n'
    )


def lint_dockerfile(content: str) -> LintReport:
    """Lint Dockerfile text for common security and reliability pitfalls."""
    report = LintReport()
    lines = [ln.strip() for ln in content.splitlines() if ln.strip() and not ln.strip().startswith("#")]

    last_user: str | None = None
    has_healthcheck = False
    for line in lines:
        upper = line.upper()
        if upper.startswith("FROM "):
            image = line.split()[1]
            match = IMAGE_TAG_RE.match(image)
            if not match or match.group("tag") == "latest":
                report.errors.append(f"Base image must use a pinned tag (not :latest): {image!r}")
        if upper.startswith(("COPY ", "ADD ")) and ".env" in line and ".env.example" not in line:
            report.errors.append(f"Refusing to copy secret '.env' file into image layer: {line!r}")
        if upper.startswith(("ENV ", "ARG ")) and any(tok in upper for tok in ("API_KEY=", "SECRET=", "PASSWORD=")):
            report.errors.append(f"Do not bake secret values in ENV/ARG: {line!r}")
        if upper.startswith("USER "):
            last_user = line.split()[1].lower()
        if upper.startswith("HEALTHCHECK "):
            has_healthcheck = True
        if "APT-GET INSTALL" in upper and "--NO-INSTALL-RECOMMENDS" not in upper:
            report.warnings.append("Use '--no-install-recommends' with apt-get install to reduce image size.")

    if last_user in {None, "root", "0"}:
        report.errors.append("Container must run as a non-root USER at runtime.")
    if not has_healthcheck:
        report.warnings.append("Missing HEALTHCHECK instruction probing /ok.")
    return report


def build_compose_spec(image_tag: str, *, host_port: int = 8123) -> dict[str, Any]:
    """Build a structured Docker Compose specification modeled on `langgraph up`."""
    return {
        "services": {
            "langgraph-postgres": {
                "image": "pgvector/pgvector:pg16",
                "volumes": ["pgdata:/var/lib/postgresql/data"],
                "healthcheck": {"test": ["CMD-SHELL", "pg_isready -U postgres"], "interval": "5s", "retries": 10},
            },
            "langgraph-redis": {
                "image": "redis:7.4-alpine",
                "command": ["redis-server", "--appendonly", "yes"],
                "healthcheck": {"test": ["CMD", "redis-cli", "ping"], "interval": "5s", "retries": 10},
            },
            "langgraph-api": {
                "image": image_tag,
                "depends_on": {
                    "langgraph-postgres": {"condition": "service_healthy"},
                    "langgraph-redis": {"condition": "service_healthy"},
                },
                "env_file": [".env"],
                "environment": {
                    "POSTGRES_URI": "postgresql://postgres:${POSTGRES_PASSWORD}@langgraph-postgres:5432/langgraph?sslmode=disable",
                    "REDIS_URI": "redis://langgraph-redis:6379",
                },
                "ports": [f"{host_port}:8000"],
                "healthcheck": {"test": ["CMD", "curl", "-sf", "http://127.0.0.1:8000/ok"], "interval": "10s"},
            },
        },
        "volumes": {"pgdata": {}},
    }


def lint_compose_spec(spec: dict[str, Any]) -> LintReport:
    """Validate Compose service pinning, healthchecks, and dependency conditions."""
    report = LintReport()
    services = spec.get("services", {})
    for name, svc in services.items():
        image = svc.get("image", "")
        match = IMAGE_TAG_RE.match(image)
        if not match or match.group("tag") == "latest":
            report.errors.append(f"Service '{name}' uses unpinned image tag: {image!r}")
        if "healthcheck" not in svc:
            report.errors.append(f"Service '{name}' is missing a healthcheck.")

    api = services.get("langgraph-api", {})
    deps = api.get("depends_on", {})
    for required in ("langgraph-postgres", "langgraph-redis"):
        cond = deps.get(required, {}).get("condition") if isinstance(deps, dict) else None
        if cond != "service_healthy":
            report.errors.append(f"'langgraph-api' must depend on '{required}' with condition 'service_healthy'.")
    if "pgdata:/var/lib/postgresql/data" not in services.get("langgraph-postgres", {}).get("volumes", []):
        report.warnings.append("Postgres service should mount a persistent named volume.")
    return report


def _run_demo() -> None:
    dockerfile = generate_dockerfile(python_version="3.12", image_distro="wolfi", os_packages=["poppler-utils"])
    df_report = lint_dockerfile(dockerfile)
    assert df_report.passed, f"Unexpected Dockerfile errors: {df_report.errors}"
    assert "apk add --no-cache poppler-utils" in dockerfile
    assert "USER 1001" in dockerfile

    # Bad Dockerfile catches all security defects
    bad_df = (
        "FROM python:latest\n"
        "COPY .env /app/.env\n"
        "ENV OPENAI_API_KEY=sk-secret\n"
        "USER root\n"
    )
    bad_report = lint_dockerfile(bad_df)
    assert not bad_report.passed
    assert len(bad_report.errors) == 4

    compose = build_compose_spec("support-agent:1.2.0", host_port=8123)
    compose_report = lint_compose_spec(compose)
    assert compose_report.passed, f"Unexpected Compose errors: {compose_report.errors}"

    # Bad Compose catches missing service_healthy and unpinned tag
    bad_compose = {"services": {"langgraph-api": {"image": "my-agent:latest", "depends_on": ["langgraph-postgres"]}}}
    bad_compose_report = lint_compose_spec(bad_compose)
    assert not bad_compose_report.passed
    assert len(bad_compose_report.errors) >= 3

    print("Generated Dockerfile:")
    print(dockerfile.strip())
    print("\nDockerfile lint passed:", df_report.passed, "| Warnings:", len(df_report.warnings))
    print("Compose lint passed   :", compose_report.passed, "| Services:", list(compose["services"]))
    print("Bad Dockerfile errors :", len(bad_report.errors))
    print("Bad Compose errors    :", len(bad_compose_report.errors))
    print("All assertions passed!")


if __name__ == "__main__":
    _run_demo()
