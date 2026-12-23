"""Offline simulator for the LangGraph API (Agent Protocol REST + SSE).

Runs completely offline using only the Python standard library (zero network
calls, API keys, Docker daemon, or `langgraph` installation required).
Models:
- SSE frame encoding/decoding (including heartbeat comments & Last-Event-ID replay)
- Agent Protocol route dispatch (`/ok`, `/info`, `/assistants/search`, `/threads`,
  `/threads/{id}/runs/stream`)
- Tenant-scoped `@auth.on.*` metadata filtering
- Offset pagination with explicit sorting
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from typing import Any


@dataclass(frozen=True)
class SSEEvent:
    """Single Server-Sent Event frame."""

    event: str
    data: Any
    event_id: str | None = None

    def encode(self) -> str:
        """Encode this event into the standard `text/event-stream` wire format."""
        lines: list[str] = []
        if self.event_id is not None:
            lines.append(f"id: {self.event_id}")
        lines.append(f"event: {self.event}")
        serialized = json.dumps(self.data, separators=(",", ":"))
        lines.append(f"data: {serialized}")
        return "\n".join(lines) + "\n\n"


def encode_heartbeat(label: str = "heartbeat") -> str:
    """Encode an SSE comment line used to keep proxies open during idle periods."""
    return f": {label}\n\n"


def parse_sse_stream(raw: str) -> list[SSEEvent]:
    """Parse raw `text/event-stream` bytes into structured `SSEEvent` objects."""
    events: list[SSEEvent] = []
    event_type = "message"
    event_id: str | None = None
    data_lines: list[str] = []

    def _flush() -> None:
        nonlocal event_type, event_id, data_lines
        if data_lines:
            joined = "\n".join(data_lines)
            payload = json.loads(joined)
            events.append(SSEEvent(event=event_type, data=payload, event_id=event_id))
        event_type = "message"
        event_id = None
        data_lines = []

    for line in raw.splitlines():
        if line == "":
            _flush()
        elif line.startswith(":"):
            # SSE comment / heartbeat — ignore per spec.
            continue
        elif line.startswith("id:"):
            event_id = line[3:].strip()
        elif line.startswith("event:"):
            event_type = line[6:].strip()
        elif line.startswith("data:"):
            data_lines.append(line[5:].lstrip(" "))
    _flush()
    return events


def replay_after(events: list[SSEEvent], last_event_id: str | None) -> list[SSEEvent]:
    """Return events strictly after `last_event_id` for resumable SSE reconnects."""
    if last_event_id is None:
        return list(events)
    for idx, ev in enumerate(events):
        if ev.event_id == last_event_id:
            return events[idx + 1 :]
    raise KeyError(f"Unknown Last-Event-ID: {last_event_id!r}")


@dataclass(frozen=True)
class AuthContext:
    """Minimal authenticated caller context modeled on `langgraph_sdk.Auth`."""

    identity: str
    tenant_id: str
    permissions: frozenset[str] = field(default_factory=frozenset)


class APIError(Exception):
    """HTTP-style error carrying a status code."""

    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


class MockAgentProtocolServer:
    """In-memory subset of the LangGraph Agent Protocol REST + SSE API."""

    def __init__(self) -> None:
        self._tokens: dict[str, AuthContext] = {
            "tok-alice": AuthContext("user-alice", "acme", frozenset({"threads:rw", "runs:rw"})),
            "tok-bob": AuthContext("user-bob", "globex", frozenset({"threads:rw", "runs:rw"})),
        }
        self._threads: dict[str, dict[str, Any]] = {}
        self._run_streams: dict[str, list[SSEEvent]] = {}
        self._counter = 0

    def _authenticate(self, headers: dict[str, str]) -> AuthContext:
        auth_header = headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            raise APIError(401, "Missing Bearer token")
        token = auth_header.removeprefix("Bearer ").strip()
        ctx = self._tokens.get(token)
        if ctx is None:
            raise APIError(401, "Invalid bearer token")
        return ctx

    def handle(
        self,
        method: str,
        path: str,
        *,
        headers: dict[str, str] | None = None,
        body: dict[str, Any] | None = None,
    ) -> tuple[int, dict[str, str], Any]:
        req_headers = headers or {}
        payload = body or {}

        # Unauthenticated liveness / info endpoints
        if method == "GET" and path == "/ok":
            return 200, {"Content-Type": "application/json"}, {"ok": True}
        if method == "GET" and path == "/info":
            return (
                200,
                {"Content-Type": "application/json"},
                {"version": "1.0.0-sim", "protocol": "agent-protocol", "stream_modes": ["updates", "messages-tuple", "custom"]},
            )

        ctx = self._authenticate(req_headers)

        if method == "POST" and path == "/threads":
            self._counter += 1
            thread_id = payload.get("thread_id") or f"thread-{self._counter:03d}"
            if thread_id in self._threads:
                raise APIError(409, f"Thread '{thread_id}' already exists")
            meta = dict(payload.get("metadata", {}))
            # Auth hook stamps tenant + owner unconditionally.
            meta["owner"] = ctx.identity
            meta["tenant_id"] = ctx.tenant_id
            record = {
                "thread_id": thread_id,
                "metadata": meta,
                "updated_at": f"2026-01-01T00:{self._counter:02d}:00Z",
                "values": {"messages": []},
            }
            self._threads[thread_id] = record
            return 200, {"Content-Type": "application/json"}, record

        if method == "POST" and path == "/threads/search":
            limit = int(payload.get("limit", 10))
            offset = int(payload.get("offset", 0))
            if not (1 <= limit <= 100) or offset < 0:
                raise APIError(422, "limit must be 1..100 and offset >= 0")
            sort_order = payload.get("sort_order", "desc")
            user_filter = payload.get("metadata", {})
            # Auth hook restricts search strictly to caller's owner & tenant.
            visible = [
                t
                for t in self._threads.values()
                if t["metadata"]["owner"] == ctx.identity
                and t["metadata"]["tenant_id"] == ctx.tenant_id
                and all(t["metadata"].get(k) == v for k, v in user_filter.items())
            ]
            visible.sort(key=lambda t: t["updated_at"], reverse=(sort_order == "desc"))
            return 200, {"Content-Type": "application/json"}, visible[offset : offset + limit]

        if method == "POST" and path.startswith("/threads/") and path.endswith("/runs/stream"):
            thread_id = path.split("/")[2]
            thread = self._threads.get(thread_id)
            if thread is None:
                raise APIError(404, f"Thread '{thread_id}' not found")
            if thread["metadata"]["owner"] != ctx.identity:
                raise APIError(403, "Forbidden: thread belongs to another user")

            self._counter += 1
            run_id = f"run-{self._counter:03d}"
            stream_modes = payload.get("stream_mode", ["updates"])
            if isinstance(stream_modes, str):
                stream_modes = [stream_modes]

            messages = payload.get("input", {}).get("messages", [])
            user_text = messages[-1]["content"] if messages else ""
            reply = f"Ack({thread_id}): {user_text}"

            events: list[SSEEvent] = [
                SSEEvent("metadata", {"run_id": run_id, "attempt": 1}, event_id=f"{run_id}-0"),
            ]
            seq = 1
            if "custom" in stream_modes:
                events.append(SSEEvent("custom", {"stage": "retrieving_context", "pct": 50}, event_id=f"{run_id}-{seq}"))
                seq += 1
            if "messages-tuple" in stream_modes:
                events.append(
                    SSEEvent(
                        "messages",
                        [{"type": "ai_chunk", "content": reply}, {"langgraph_node": "respond"}],
                        event_id=f"{run_id}-{seq}",
                    )
                )
                seq += 1
            if "updates" in stream_modes:
                events.append(
                    SSEEvent(
                        "updates",
                        {"respond": {"messages": [{"type": "ai", "content": reply}]}},
                        event_id=f"{run_id}-{seq}",
                    )
                )
                seq += 1
            events.append(SSEEvent("end", None, event_id=f"{run_id}-{seq}"))
            self._run_streams[run_id] = events

            last_id = req_headers.get("Last-Event-ID")
            sliced = replay_after(events, last_id)
            wire = encode_heartbeat() + "".join(ev.encode() for ev in sliced)
            return (
                200,
                {
                    "Content-Type": "text/event-stream",
                    "X-Accel-Buffering": "no",
                    "Content-Location": f"/threads/{thread_id}/runs/{run_id}",
                },
                wire,
            )

        raise APIError(404, f"Route not found: {method} {path}")


def _run_demo() -> None:
    server = MockAgentProtocolServer()
    alice = {"Authorization": "Bearer tok-alice"}
    bob = {"Authorization": "Bearer tok-bob"}

    status, _, ok_body = server.handle("GET", "/ok")
    assert status == 200 and ok_body == {"ok": True}

    # Unauthenticated request rejected with 401
    try:
        server.handle("POST", "/threads", body={})
    except APIError as exc:
        assert exc.status_code == 401
    else:
        raise AssertionError("Expected 401 for missing bearer token")

    # Alice creates 3 threads; Bob creates 1 thread
    for tag in ("billing", "shipping", "billing"):
        status, _, _ = server.handle("POST", "/threads", headers=alice, body={"metadata": {"topic": tag}})
        assert status == 200
    server.handle("POST", "/threads", headers=bob, body={"metadata": {"topic": "billing"}})

    # Tenant isolation + pagination check
    _, _, page1 = server.handle("POST", "/threads/search", headers=alice, body={"limit": 2, "offset": 0, "sort_order": "desc"})
    _, _, page2 = server.handle("POST", "/threads/search", headers=alice, body={"limit": 2, "offset": 2, "sort_order": "desc"})
    assert len(page1) == 2 and len(page2) == 1
    assert all(t["metadata"]["tenant_id"] == "acme" for t in page1 + page2)

    # Cross-tenant access blocked with 403
    alice_thread_id = page1[0]["thread_id"]
    try:
        server.handle("POST", f"/threads/{alice_thread_id}/runs/stream", headers=bob, body={})
    except APIError as exc:
        assert exc.status_code == 403
    else:
        raise AssertionError("Expected 403 for cross-tenant run attempt")

    # Multi-mode SSE streaming + heartbeat comment filtering + Last-Event-ID replay
    status, resp_headers, raw_sse = server.handle(
        "POST",
        f"/threads/{alice_thread_id}/runs/stream",
        headers=alice,
        body={
            "stream_mode": ["custom", "messages-tuple", "updates"],
            "input": {"messages": [{"role": "user", "content": "Where is order #42?"}]},
        },
    )
    assert status == 200
    assert resp_headers["Content-Type"] == "text/event-stream"
    assert resp_headers["X-Accel-Buffering"] == "no"

    parsed = parse_sse_stream(raw_sse)
    assert [ev.event for ev in parsed] == ["metadata", "custom", "messages", "updates", "end"]
    missed = replay_after(parsed, parsed[1].event_id)
    assert [ev.event for ev in missed] == ["messages", "updates", "end"]

    print("Sample SSE stream:")
    print(raw_sse.strip())
    print("\nPagination verified: page1=2, page2=1 (tenant='acme' only)")
    print("Replayed events after", parsed[1].event_id, ":", [ev.event for ev in missed])
    print("All assertions passed!")


if __name__ == "__main__":
    _run_demo()
