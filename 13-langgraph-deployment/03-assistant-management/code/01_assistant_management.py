"""Offline versioned Assistant Registry modeled on LangGraph Server (`langgraph-sdk`).

Runs completely offline using only the Python standard library (zero network
calls, API keys, Docker daemon, or `langgraph` installation required).
Models:
- Auto-registered default assistants per `graph_id`
- `create()` with `if_exists` (`"raise"` | `"do_nothing"`) idempotency
- Immutable `assistant_versions` ledger created on every `update()`
- Atomic `set_latest(assistant_id, version)` rollback
- Metadata-filtered `search()` and `get_schemas()` discovery
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
import json
from typing import Any
import uuid

SECRET_KEY_TOKENS = ("API_KEY", "SECRET", "PASSWORD", "TOKEN")


@dataclass(frozen=True)
class AssistantVersion:
    """Immutable snapshot of an assistant configuration."""

    assistant_id: str
    graph_id: str
    version: int
    name: str
    description: str
    context: dict[str, Any]
    metadata: dict[str, Any]
    created_at: str


@dataclass
class _AssistantRecord:
    assistant_id: str
    graph_id: str
    active_version: int
    versions: list[AssistantVersion] = field(default_factory=list)


def _reject_secret_keys(mapping: dict[str, Any]) -> None:
    bad = [k for k in mapping if any(tok in k.upper() for tok in SECRET_KEY_TOKENS)]
    if bad:
        raise ValueError(f"Refusing to store secret-like keys in assistant config: {bad}")


class MockAssistantRegistry:
    """In-memory equivalent of LangGraph Server's assistant management layer."""

    def __init__(self, graph_schemas: dict[str, dict[str, Any]]) -> None:
        self._graph_schemas = deepcopy(graph_schemas)
        self._records: dict[str, _AssistantRecord] = {}
        self._aliases: dict[str, str] = {}
        self._tick = 0
        # Seed default auto-created assistant for each declared graph_id.
        for graph_id in graph_schemas:
            default_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"langgraph.default.{graph_id}"))
            self.create(
                graph_id=graph_id,
                assistant_id=default_id,
                name=graph_id,
                description=f"Default assistant for graph '{graph_id}'",
                metadata={"created_by": "system"},
                if_exists="do_nothing",
            )
            self._aliases[graph_id] = default_id

    def _next_ts(self) -> str:
        self._tick += 1
        return f"2026-01-01T00:{self._tick:02d}:00Z"

    def _resolve_id(self, assistant_id: str) -> str:
        return self._aliases.get(assistant_id, assistant_id)

    def _to_dict(self, snap: AssistantVersion) -> dict[str, Any]:
        return {
            "assistant_id": snap.assistant_id,
            "graph_id": snap.graph_id,
            "version": snap.version,
            "name": snap.name,
            "description": snap.description,
            "context": deepcopy(snap.context),
            "metadata": deepcopy(snap.metadata),
            "created_at": snap.created_at,
        }

    def create(
        self,
        graph_id: str,
        *,
        assistant_id: str | None = None,
        name: str = "",
        description: str = "",
        context: dict[str, Any] | None = None,
        metadata: dict[str, Any] | None = None,
        if_exists: str = "raise",
    ) -> dict[str, Any]:
        if graph_id not in self._graph_schemas:
            raise KeyError(f"Unknown graph_id: {graph_id!r}")
        if if_exists not in {"raise", "do_nothing"}:
            raise ValueError(f"Unsupported if_exists={if_exists!r}")

        aid = assistant_id or str(uuid.uuid4())
        if aid in self._records:
            if if_exists == "do_nothing":
                return self.get(aid)
            raise ValueError(f"Assistant '{aid}' already exists")

        ctx = dict(context or {})
        meta = dict(metadata or {})
        _reject_secret_keys(ctx)
        _reject_secret_keys(meta)

        v1 = AssistantVersion(
            assistant_id=aid,
            graph_id=graph_id,
            version=1,
            name=name or graph_id,
            description=description,
            context=ctx,
            metadata=meta,
            created_at=self._next_ts(),
        )
        self._records[aid] = _AssistantRecord(assistant_id=aid, graph_id=graph_id, active_version=1, versions=[v1])
        return self._to_dict(v1)

    def get(self, assistant_id: str) -> dict[str, Any]:
        aid = self._resolve_id(assistant_id)
        rec = self._records.get(aid)
        if rec is None:
            raise KeyError(f"Assistant '{assistant_id}' not found")
        snap = next(v for v in rec.versions if v.version == rec.active_version)
        return self._to_dict(snap)

    def update(
        self,
        assistant_id: str,
        *,
        name: str | None = None,
        description: str | None = None,
        context: dict[str, Any] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Append a new immutable version and advance the active pointer."""
        aid = self._resolve_id(assistant_id)
        rec = self._records[aid]
        latest_existing = rec.versions[-1]

        new_ctx = deepcopy(latest_existing.context)
        if context:
            _reject_secret_keys(context)
            new_ctx.update(context)

        new_meta = deepcopy(latest_existing.metadata)
        if metadata:
            _reject_secret_keys(metadata)
            new_meta.update(metadata)

        next_version = latest_existing.version + 1
        snap = AssistantVersion(
            assistant_id=aid,
            graph_id=rec.graph_id,
            version=next_version,
            name=name if name is not None else latest_existing.name,
            description=description if description is not None else latest_existing.description,
            context=new_ctx,
            metadata=new_meta,
            created_at=self._next_ts(),
        )
        rec.versions.append(snap)
        rec.active_version = next_version
        return self._to_dict(snap)

    def get_versions(self, assistant_id: str) -> list[dict[str, Any]]:
        aid = self._resolve_id(assistant_id)
        rec = self._records[aid]
        return [self._to_dict(v) for v in reversed(rec.versions)]

    def set_latest(self, assistant_id: str, version: int) -> dict[str, Any]:
        """Atomically point `latest` to an existing historical version."""
        aid = self._resolve_id(assistant_id)
        rec = self._records[aid]
        match = next((v for v in rec.versions if v.version == version), None)
        if match is None:
            raise KeyError(f"Version {version} does not exist for assistant '{aid}'")
        rec.active_version = version
        return self._to_dict(match)

    def resolve_run_context(self, assistant_id: str, run_overrides: dict[str, Any] | None = None) -> dict[str, Any]:
        """Merge persisted assistant context with per-run overrides (run wins)."""
        merged = self.get(assistant_id)["context"]
        if run_overrides:
            merged.update(run_overrides)
        return merged

    def search(
        self,
        *,
        graph_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for rec in self._records.values():
            if graph_id and rec.graph_id != graph_id:
                continue
            active = self.get(rec.assistant_id)
            if metadata and not all(active["metadata"].get(k) == v for k, v in metadata.items()):
                continue
            results.append(active)
        return results[:limit]

    def get_schemas(self, assistant_id: str) -> dict[str, Any]:
        active = self.get(assistant_id)
        return deepcopy(self._graph_schemas[active["graph_id"]])


def _run_demo() -> None:
    schemas = {
        "support_graph": {
            "input_schema": {"type": "object", "properties": {"messages": {"type": "array"}}},
            "context_schema": {
                "type": "object",
                "properties": {
                    "system_prompt": {"type": "string"},
                    "model_name": {"type": "string"},
                },
            },
        }
    }
    registry = MockAssistantRegistry(schemas)

    # Default assistant is accessible via graph_id alias
    default_assistant = registry.get("support_graph")
    assert default_assistant["metadata"]["created_by"] == "system"

    # Idempotent seeding with deterministic UUID
    billing_id = "11111111-1111-1111-1111-111111111111"
    v1 = registry.create(
        "support_graph",
        assistant_id=billing_id,
        name="Billing Specialist",
        context={"system_prompt": "Focus on invoices.", "model_name": "gpt-4o-mini"},
        metadata={"tenant_id": "acme", "team": "finance"},
        if_exists="do_nothing",
    )
    v1_repeat = registry.create(
        "support_graph",
        assistant_id=billing_id,
        name="Ignored Duplicate",
        if_exists="do_nothing",
    )
    assert v1["version"] == 1 and v1_repeat["name"] == "Billing Specialist"

    # Immutable update creates v2 without mutating v1
    v2 = registry.update(
        billing_id,
        context={"model_name": "gpt-4o"},
        metadata={"release": "canary"},
    )
    assert v2["version"] == 2
    assert v2["context"]["system_prompt"] == "Focus on invoices."
    assert v2["context"]["model_name"] == "gpt-4o"

    versions = registry.get_versions(billing_id)
    assert [v["version"] for v in versions] == [2, 1]
    assert versions[1]["context"]["model_name"] == "gpt-4o-mini"

    # Emergency rollback to v1
    rolled_back = registry.set_latest(billing_id, version=1)
    assert rolled_back["version"] == 1
    assert registry.get(billing_id)["context"]["model_name"] == "gpt-4o-mini"

    # Run override merges cleanly
    effective = registry.resolve_run_context(billing_id, {"model_name": "gpt-4o-eval"})
    assert effective == {"system_prompt": "Focus on invoices.", "model_name": "gpt-4o-eval"}

    # Secret hygiene check
    try:
        registry.update(billing_id, context={"OPENAI_API_KEY": "should-fail"})
    except ValueError:
        pass
    else:
        raise AssertionError("Expected ValueError for secret-like key in context")

    matches = registry.search(graph_id="support_graph", metadata={"tenant_id": "acme"})
    assert len(matches) == 1 and matches[0]["assistant_id"] == billing_id
    assert "context_schema" in registry.get_schemas(billing_id)

    print("Active Billing Assistant after rollback:")
    print(json.dumps(registry.get(billing_id), indent=2))
    print("\nEffective run context:", effective)
    print("Version history:", [f"v{v['version']} ({v['context']['model_name']})" for v in versions])
    print("All assertions passed!")


if __name__ == "__main__":
    _run_demo()
