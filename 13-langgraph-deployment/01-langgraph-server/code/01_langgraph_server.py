"""Offline validator and preflight simulator for LangGraph Server (`langgraph.json`).

This script runs completely offline using only the Python standard library (zero
network calls, API keys, Docker daemon, or `langgraph` installation required).
It mirrors the `langgraph.json` schema and `langgraph-cli` (`dev`, `up`, `build`)
validation contracts used by LangGraph Server / LangSmith Deployment (`>=1.0.0`).

Real-world counterpart:
    langgraph dev --config langgraph.json --port 2024
    langgraph up --config langgraph.json --port 8123 --watch
    langgraph build -t my-agent:1.0.0 --config langgraph.json
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import re
from typing import Any

ALLOWED_IMAGE_DISTROS = frozenset({"debian", "bookworm", "wolfi"})
ALLOWED_TOP_LEVEL_KEYS = frozenset(
    {
        "$schema",
        "python_version",
        "node_version",
        "dependencies",
        "graphs",
        "env",
        "image_distro",
        "dockerfile_lines",
        "store",
        "checkpointer",
        "auth",
        "http",
        "ui",
    }
)
PYTHON_VERSION_RE = re.compile(r"^(\d+)\.(\d+)$")
GRAPH_ID_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9_-]{0,63}$")
ENTRYPOINT_RE = re.compile(r"^(?P<module>[./\\a-zA-Z0-9_-]+(?:\.py)?):(?P<symbol>[a-zA-Z_][a-zA-Z0-9_]*)$")
SEMVER_RE = re.compile(r"^v?\d+\.\d+\.\d+(?:[-+][a-zA-Z0-9.-]+)?$")


@dataclass(frozen=True)
class GraphEntrypoint:
    """Parsed `module:symbol` reference declared in `langgraph.json`."""

    graph_id: str
    raw_spec: str
    module_path: str
    symbol: str


@dataclass
class ValidationReport:
    """Result of validating a `langgraph.json` manifest."""

    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    entrypoints: list[GraphEntrypoint] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return not self.errors


def parse_graph_entrypoint(graph_id: str, spec: str) -> GraphEntrypoint:
    """Parse and validate a `./path/to/file.py:symbol` or `pkg.mod:symbol` spec."""
    if not isinstance(spec, str) or ":" not in spec:
        raise ValueError(f"Graph '{graph_id}' entrypoint must use 'path_or_module:symbol' format, got {spec!r}")
    match = ENTRYPOINT_RE.match(spec.strip())
    if not match:
        raise ValueError(f"Graph '{graph_id}' has invalid entrypoint syntax: {spec!r}")
    return GraphEntrypoint(
        graph_id=graph_id,
        raw_spec=spec.strip(),
        module_path=match.group("module"),
        symbol=match.group("symbol"),
    )


def validate_langgraph_config(config: dict[str, Any]) -> ValidationReport:
    """Validate a parsed `langgraph.json` dictionary against Server schema rules."""
    report = ValidationReport()

    if not isinstance(config, dict):
        report.errors.append("Root configuration must be a JSON object.")
        return report

    unknown_keys = sorted(set(config.keys()) - ALLOWED_TOP_LEVEL_KEYS)
    if unknown_keys:
        report.warnings.append(f"Unknown top-level keys ignored by schema check: {unknown_keys}")

    # 1. dependencies (required, non-empty list of strings)
    deps = config.get("dependencies")
    if not isinstance(deps, list) or not deps or not all(isinstance(d, str) and d.strip() for d in deps):
        report.errors.append("'dependencies' must be a non-empty list of non-empty strings (e.g., ['.']).")

    # 2. graphs (required, non-empty mapping of graph_id -> entrypoint)
    graphs = config.get("graphs")
    if not isinstance(graphs, dict) or not graphs:
        report.errors.append("'graphs' must be a non-empty object mapping graph_id to entrypoint.")
    else:
        for graph_id, spec in graphs.items():
            if not GRAPH_ID_RE.match(str(graph_id)):
                report.errors.append(f"Invalid graph_id '{graph_id}': use letters, digits, '_' or '-'.")
            try:
                report.entrypoints.append(parse_graph_entrypoint(str(graph_id), spec))
            except ValueError as exc:
                report.errors.append(str(exc))

    # 3. python_version (optional, major.minor >= 3.11)
    if "python_version" in config:
        py_ver = config["python_version"]
        match = PYTHON_VERSION_RE.match(str(py_ver)) if isinstance(py_ver, str) else None
        if not match:
            report.errors.append(f"'python_version' must use 'major.minor' format (e.g. '3.12'), got {py_ver!r}.")
        else:
            major, minor = int(match.group(1)), int(match.group(2))
            if (major, minor) < (3, 11):
                report.errors.append(f"'python_version' must be >= 3.11, got '{py_ver}'.")

    # 4. image_distro (optional enum)
    distro = config.get("image_distro", "debian")
    if distro not in ALLOWED_IMAGE_DISTROS:
        report.errors.append(
            f"'image_distro' must be one of {sorted(ALLOWED_IMAGE_DISTROS)}, got {distro!r}."
        )
    elif distro == "debian":
        report.warnings.append("Consider 'image_distro': 'wolfi' for smaller, hardened production containers.")

    # 5. env (optional string path or dict without hardcoded obvious secrets)
    if "env" in config:
        env_val = config["env"]
        if isinstance(env_val, str):
            if not env_val.strip():
                report.errors.append("'env' file path cannot be empty.")
        elif isinstance(env_val, dict):
            suspicious = [k for k in env_val if any(tok in k.upper() for tok in ("KEY", "SECRET", "TOKEN", "PASSWORD"))]
            if suspicious:
                report.warnings.append(
                    f"Inline secret-like keys in 'env' dict ({suspicious}); prefer a '.env' file or secret manager."
                )
        else:
            report.errors.append("'env' must be either a '.env' file path string or a key-value dict.")

    # 6. store.index validation
    store = config.get("store")
    if isinstance(store, dict) and "index" in store:
        index_cfg = store["index"]
        if not isinstance(index_cfg, dict) or "embed" not in index_cfg or "dims" not in index_cfg:
            report.errors.append("'store.index' requires both 'embed' and 'dims' fields.")
        elif not isinstance(index_cfg["dims"], int) or index_cfg["dims"] <= 0:
            report.errors.append("'store.index.dims' must be a positive integer.")

    # 7. Optional hook entrypoints (auth.path, http.app)
    for section, key in (("auth", "path"), ("http", "app")):
        block = config.get(section)
        if isinstance(block, dict) and key in block:
            try:
                parse_graph_entrypoint(f"{section}.{key}", block[key])
            except ValueError as exc:
                report.errors.append(str(exc))

    # 8. dockerfile_lines hygiene
    docker_lines = config.get("dockerfile_lines", [])
    if not isinstance(docker_lines, list) or not all(isinstance(line, str) for line in docker_lines):
        report.errors.append("'dockerfile_lines' must be a list of strings.")
    else:
        for line in docker_lines:
            if "pip install" in line.lower():
                report.warnings.append(
                    "Found 'pip install' in dockerfile_lines; prefer declaring Python deps in 'dependencies'/pyproject.toml."
                )

    return report


def build_cli_command(
    mode: str,
    config_path: str = "langgraph.json",
    *,
    port: int = 2024,
    host: str = "127.0.0.1",
    watch: bool = False,
    image_tag: str | None = None,
    platform: str | None = None,
    target_env: str = "development",
) -> list[str]:
    """Construct a safe argument list for `langgraph dev`, `up`, or `build`."""
    if mode == "dev":
        if target_env == "production":
            raise ValueError("Refusing to build a 'langgraph dev' command for production.")
        return ["langgraph", "dev", "--config", config_path, "--host", host, "--port", str(port)]
    if mode == "up":
        cmd = ["langgraph", "up", "--config", config_path, "--port", str(port)]
        if watch:
            cmd.append("--watch")
        return cmd
    if mode == "build":
        if not image_tag or ":" not in image_tag:
            raise ValueError("'image_tag' must include a name and tag, e.g. 'support-agent:1.2.0'.")
        _, tag = image_tag.rsplit(":", 1)
        if target_env == "production" and (tag == "latest" or not SEMVER_RE.match(tag)):
            raise ValueError(f"Production builds require a pinned semver tag, got {tag!r}.")
        cmd = ["langgraph", "build", "-t", image_tag, "--config", config_path]
        if platform:
            cmd.extend(["--platform", platform])
        return cmd
    raise ValueError(f"Unsupported mode {mode!r}; expected 'dev', 'up', or 'build'.")


def simulate_server_boot(config: dict[str, Any]) -> dict[str, Any]:
    """Simulate Agent Server startup preflight and return a runtime summary."""
    report = validate_langgraph_config(config)
    if not report.is_valid:
        raise ValueError(f"Cannot boot server; invalid langgraph.json: {report.errors}")

    return {
        "status": "ready",
        "image_distro": config.get("image_distro", "debian"),
        "python_version": config.get("python_version", "3.11"),
        "loaded_graphs": [ep.graph_id for ep in report.entrypoints],
        "has_auth": "auth" in config,
        "has_custom_http": "http" in config,
        "has_semantic_store": bool(config.get("store", {}).get("index")),
        "warnings": report.warnings,
    }


def _run_demo() -> None:
    valid_config: dict[str, Any] = {
        "$schema": "https://langgra.ph/schema.json",
        "python_version": "3.12",
        "dependencies": ["."],
        "graphs": {
            "support_agent": "./src/agent.py:graph",
            "triage_agent": "./src/triage.py:make_graph",
        },
        "env": ".env",
        "image_distro": "wolfi",
        "store": {
            "index": {
                "embed": "openai:text-embedding-3-small",
                "dims": 1536,
                "fields": ["$"],
            }
        },
        "auth": {"path": "./src/security.py:auth"},
        "http": {"app": "./src/routes.py:app"},
    }

    report = validate_langgraph_config(valid_config)
    assert report.is_valid, f"Expected valid config, got errors: {report.errors}"
    assert [ep.graph_id for ep in report.entrypoints] == ["support_agent", "triage_agent"]
    assert report.entrypoints[1].symbol == "make_graph"

    boot_summary = simulate_server_boot(valid_config)
    assert boot_summary["status"] == "ready"
    assert boot_summary["has_auth"] is True
    assert boot_summary["has_semantic_store"] is True

    # Invalid config catches multiple schema issues at once
    bad_config: dict[str, Any] = {
        "python_version": "3.10",
        "dependencies": [],
        "graphs": {"bad id!": "missing_colon"},
        "image_distro": "alpine",
        "env": {"OPENAI_API_KEY": "do-not-hardcode"},
        "store": {"index": {"dims": -1}},
        "dockerfile_lines": ["RUN pip install requests"],
    }
    bad_report = validate_langgraph_config(bad_config)
    assert not bad_report.is_valid
    assert len(bad_report.errors) >= 5
    assert any("Inline secret-like" in w for w in bad_report.warnings)
    assert any("pip install" in w for w in bad_report.warnings)

    dev_cmd = build_cli_command("dev", port=2024)
    up_cmd = build_cli_command("up", port=8123, watch=True)
    build_cmd = build_cli_command(
        "build",
        image_tag="support-agent:1.2.0",
        platform="linux/amd64",
        target_env="production",
    )
    assert dev_cmd[:2] == ["langgraph", "dev"]
    assert "--watch" in up_cmd
    assert build_cmd == [
        "langgraph",
        "build",
        "-t",
        "support-agent:1.2.0",
        "--config",
        "langgraph.json",
        "--platform",
        "linux/amd64",
    ]

    # Safety guards
    for kwargs in (
        {"mode": "dev", "target_env": "production"},
        {"mode": "build", "image_tag": "support-agent:latest", "target_env": "production"},
    ):
        try:
            build_cli_command(**kwargs)  # type: ignore[arg-type]
        except ValueError:
            pass
        else:
            raise AssertionError(f"Expected ValueError for {kwargs}")

    print("Boot Summary:")
    print(json.dumps(boot_summary, indent=2))
    print("\nCLI Commands:")
    print("  dev  :", " ".join(dev_cmd))
    print("  up   :", " ".join(up_cmd))
    print("  build:", " ".join(build_cmd))
    print("\nBad config detected", len(bad_report.errors), "errors and", len(bad_report.warnings), "warnings.")
    print("All assertions passed!")


if __name__ == "__main__":
    _run_demo()
