# Notes — LangGraph Server

> Module: **13 — LangGraph Deployment** | Lesson: **01**

---

## 1. Introduction

Moving a LangGraph agent from a Jupyter notebook into a live service exposes a class of engineering challenges that raw script execution never encounters: concurrent user messages on the same thread, multi-minute tool loops that outlive HTTP request timeouts, durable checkpoint storage across restarts, schema discovery for frontends, and visual step-by-step debugging. **LangGraph Server** (also referred to as the **LangSmith Agent Server** under **LangSmith Deployment**) is the purpose-built orchestration runtime created to solve these problems out of the box.

## 2. What Is the Concept?

**LangGraph Server** is a stateful, HTTP/SSE application server that hosts one or more compiled LangGraph graphs declared in a `langgraph.json` manifest. Instead of forcing every team to hand-roll FastAPI routes, database migrations, Redis task queues, cancellation tokens, and streaming encoders, it exposes a standardized **Agent Protocol** API backed by a managed persistence layer (`checkpointer` + `store`), a background worker queue, and tight integration with **LangSmith Studio**.

It can be executed in three modes:

1. **In-memory local dev server (`langgraph dev`)** — zero Docker required, hot reload enabled, pickle-backed local persistence for rapid iteration.
2. **Containerized local stack (`langgraph up`)** — Docker Compose running the Agent Server, PostgreSQL, and Redis to mirror production semantics locally.
3. **Production deployment (`langgraph build` → self-hosted / Cloud / Hybrid)** — immutable container image deployed behind a load balancer in LangSmith Cloud, your VPC (Hybrid / BYOC), or self-hosted Kubernetes/Docker.

## 3. Why It Is Important

- **Eliminates boilerplate infrastructure:** Streaming, human-in-the-loop pause/resume, time travel, cron jobs, and double-texting policies ship natively.
- **Separates graph logic from serving infrastructure:** Your Python module only exports a compiled graph (`graph = builder.compile()`); the server injects durable PostgreSQL checkpointers and cross-thread stores automatically at runtime.
- **Reproducible builds:** `langgraph.json` pins `python_version`, `image_distro`, `dependencies`, and graph entrypoints in one declarative contract.
- **Seamless Studio debugging:** Local and deployed servers expose graph topology and state history endpoints consumed directly by LangSmith Studio.

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **Agent Server** | The HTTP + worker runtime serving graphs over the Agent Protocol (formerly called LangGraph API Server / Platform Server). |
| **`langgraph.json`** | Declarative project configuration file consumed by `langgraph-cli` to locate graphs, dependencies, env vars, auth, store, checkpointer, and Docker options. |
| **Graph Entrypoint** | A string in the format `./path/to/module.py:symbol` (or `pkg.mod:symbol`) pointing to a compiled `CompiledStateGraph` or async graph factory function. |
| **Graph Factory** | A zero-arg or `(config: RunnableConfig)` callable (sync or async) returning a compiled graph, useful when runtime secrets or dynamic tool sets are needed. |
| **Worker Loop** | Background process consuming queued runs from Redis (or an in-memory queue in `langgraph dev`) and executing graph supersteps. |
| **Runtime-Injected Persistence** | Checkpointer and `BaseStore` provided automatically by the server so graphs omit `MemorySaver()` in deployed mode. |
| **`image_distro`** | Base container OS image (`"debian"`, `"bookworm"`, or `"wolfi"`) used by `langgraph build` / `langgraph up`. |
| **LangSmith Studio** | Interactive UI for visualizing graph nodes, inspecting checkpoint diffs, replaying/forking threads, and testing prompts against a running server. |

## 5. How It Works Internally

1. **Manifest Loading & Validation:** `langgraph-cli` parses `langgraph.json`, validates schema keys (`python_version >= 3.11`, valid `graphs` mapping, readable `env` file path, valid `image_distro`), and resolves dependency paths.
2. **Dynamic Graph Import:** On boot, the server imports every `module:variable` entrypoint in `graphs`. If the symbol is a `CompiledStateGraph`, it binds the server's configured `checkpointer` and `store` to it. If it is a factory callable, the server invokes it per run or startup lifecycle with `RunnableConfig`.
3. **Database Initialization & Migrations:** In production/`langgraph up`, the server runs idempotent PostgreSQL migrations creating tables for assistants, assistant versions, threads, checkpoints, checkpoint writes, runs, crons, and store items.
4. **Dual-Plane Execution:**
   - **Web / API Plane** handles authentication, schema validation, CRUD endpoints, and SSE subscriptions.
   - **Queue / Worker Plane** pulls queued runs via Redis/DB locks, enforces `multitask_strategy` per thread, executes Pregel supersteps, persists checkpoints after each step, and publishes streaming chunks back to subscribed API processes via pub/sub.
5. **Hot Reload (`langgraph dev`):** File watchers detect edits inside `dependencies` directories and reload graph modules cleanly without restarting your terminal session.

## 6. Architecture & Execution Flow

```mermaid
flowchart TB
    subgraph Dev["Developer Machine"]
        LGJSON["langgraph.json"]
        CODE["./src/agent.py:graph"]
        CLI["langgraph-cli (dev / up / build)"]
    end

    subgraph Runtime["LangGraph Server Runtime"]
        API["HTTP / Agent Protocol API (FastAPI / Starlette)"]
        AUTH["Auth Hook (auth.path)"]
        REG["Graph Registry (module:symbol loader)"]
        QUEUE["Task Queue (in-memory or Redis)"]
        WORKER["Run Worker Pool (Pregel Executor)"]
        DB[("Checkpointer + Store (in-mem pickle or Postgres)")]
    end

    UI["LangSmith Studio / SDK Client"] --> API
    LGJSON --> CLI --> REG
    CODE --> REG
    API --> AUTH --> QUEUE --> WORKER
    WORKER --> REG
    WORKER --> DB
    WORKER -- "pub/sub chunks" --> API
    API -- "SSE stream" --> UI
```

## 7. Important APIs, Classes, Methods & Parameters

### `langgraph.json` Top-Level Schema

| Key | Type | Required | Description |
| :--- | :--- | :---: | :--- |
| `dependencies` | `list[str]` | Yes | Local paths (e.g. `["."]`, `["./shared"]`) or pip requirements installed into the runtime environment. |
| `graphs` | `dict[str, str]` | Yes | Maps logical `graph_id` to `./file.py:variable` or `module:factory`. |
| `python_version` | `str` | No | Python major.minor version (`"3.11"`, `"3.12"`, `"3.13"`). Must be `>= 3.11`. |
| `node_version` | `str` | No | Node.js major version (e.g. `"20"`) when serving JS/TS graphs or hybrid assets. |
| `env` | `str \| dict[str, str]` | No | Path to `.env` file (e.g. `".env"`) or explicit key-value map. Never commit secrets inside `langgraph.json`. |
| `image_distro` | `str` | No | Docker base distro: `"debian"` (default), `"bookworm"`, or `"wolfi"` (hardened minimal image). |
| `dockerfile_lines` | `list[str]` | No | Extra Dockerfile instructions (e.g., installing OS packages like `poppler-utils` or `ffmpeg`). |
| `store` | `dict` | No | Long-term `BaseStore` configuration (e.g., semantic `index` with `embed`, `dims`, and `fields`, plus TTL settings). |
| `checkpointer` | `dict` | No | Built-in thread checkpointer configuration (e.g., checkpoint TTL / pruning strategy). |
| `auth` | `dict` | No | Custom auth provider (`{"path": "./src/auth.py:auth"}`) using `langgraph_sdk.Auth`. |
| `http` | `dict` | No | Custom FastAPI/Starlette app mount (`{"app": "./src/webapp.py:app"}`), CORS overrides, or disabled default routes. |
| `ui` | `dict` | No | Maps graph IDs to generative UI component modules for LangSmith Studio / client rendering. |

### `langgraph-cli` Commands & Key Flags

| Command | Purpose | Key Flags |
| :--- | :--- | :--- |
| `langgraph dev` | Lightweight in-memory server with hot reload and Studio link | `--config langgraph.json`, `--port 2024`, `--host 127.0.0.1`, `--no-reload`, `--no-browser`, `--tunnel`, `--allow-blocking` |
| `langgraph up` | Full local Docker stack (Server + Postgres + Redis) | `--config langgraph.json`, `--port 8123`, `--watch`, `--recreate`, `--postgres-uri`, `--docker-compose` |
| `langgraph build` | Build a standalone production Docker image | `-t my-agent:1.0.0`, `--config langgraph.json`, `--platform linux/amd64`, `--no-pull` |
| `langgraph new` | Scaffold a starter project with `langgraph.json` and graph | `[path]`, `--template` |
| `langgraph dockerfile` | Generate the exact `Dockerfile` for custom CI/CD pipelines | `<output_path>`, `--config langgraph.json`, `--add-docker-compose` |

## 8. Syntax & Code Explanations

### Minimal `langgraph.json`

```json
{
  "$schema": "https://langgra.ph/schema.json",
  "python_version": "3.12",
  "dependencies": ["."],
  "graphs": {
    "support_agent": "./src/agent.py:graph",
    "triage_agent": "./src/triage.py:make_graph"
  },
  "env": ".env",
  "image_distro": "wolfi",
  "store": {
    "index": {
      "embed": "openai:text-embedding-3-small",
      "dims": 1536,
      "fields": ["$"]
    }
  },
  "auth": {
    "path": "./src/security.py:auth"
  },
  "http": {
    "app": "./src/routes.py:app"
  }
}
```

### Why You Omit `MemorySaver()` in Server-Managed Graphs

In a standalone script, you write:

```python
graph = builder.compile(checkpointer=MemorySaver())
```

In a LangGraph Server project, **do not pass a custom in-memory checkpointer** to `.compile()`:

```python
# src/agent.py
graph = builder.compile()
```

Why? Because the server replaces/attaches its durable checkpointer (PostgreSQL in `langgraph up`/production, or persistent local pickle in `langgraph dev`) during graph loading. Passing `MemorySaver()` raises a runtime warning or error on server boot because in-memory state cannot survive multi-replica failover or background worker handoff.

## 9. Step-by-Step Implementation

1. **Create project layout:**
   ```text
   my-agent/
   ├── langgraph.json
   ├── pyproject.toml
   ├── .env.example
   └── src/
       ├── __init__.py
       ├── agent.py
       └── security.py
   ```
2. **Define and compile your graph (`langgraph>=1.0.0`)** without hardcoding `MemorySaver()`.
3. **Declare the entrypoint in `langgraph.json`** using `./src/agent.py:graph`.
4. **Install CLI tooling** (in a real dev environment):
   ```bash
   pip install -U "langgraph>=1.0.0" "langgraph-cli[inmem]" langgraph-sdk
   ```
5. **Run the offline preflight validator** in this repo first:
   ```bash
   python code/01_langgraph_server.py
   ```
6. **Start local dev server** (`langgraph dev`), inspect the OpenAPI docs at `http://127.0.0.1:2024/docs`, and open LangSmith Studio using the printed URL.
7. **Parity-check with Docker** (`langgraph up --watch`) before promoting the image built via `langgraph build -t my-agent:1.0.0`.

## 10. Practical Examples

### Example A: Server-Ready Graph Module (`langgraph>=1.0.0`)

```python
# src/agent.py
from typing import Annotated, TypedDict
from langchain_core.messages import AnyMessage, AIMessage
from langgraph.graph import StateGraph, START, END, add_messages


class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]


def respond(state: AgentState) -> dict:
    last_text = state["messages"][-1].content if state["messages"] else ""
    return {"messages": [AIMessage(content=f"Echo: {last_text}")]}


builder = StateGraph(AgentState)
builder.add_node("respond", respond)
builder.add_edge(START, "respond")
builder.add_edge("respond", END)

# Omit checkpointer here; LangGraph Server injects durable persistence.
graph = builder.compile()
```

### Example B: Graph Factory for Runtime Config Injection

```python
# src/triage.py
from langchain_core.runnables import RunnableConfig
from langgraph.graph import StateGraph, START, END


def make_graph(config: RunnableConfig):
    configurable = config.get("configurable", {})
    tier = configurable.get("tier", "standard")

    builder = StateGraph(dict)

    def route(state: dict) -> dict:
        return {"tier": tier, "status": "triaged"}

    builder.add_node("route", route)
    builder.add_edge(START, "route")
    builder.add_edge("route", END)
    return builder.compile()
```

### Example C: Launching & Checking Locally

```bash
# Rapid iteration (in-memory + hot reload)
langgraph dev --config langgraph.json --port 2024

# Production parity (Docker + Postgres + Redis)
langgraph up --config langgraph.json --port 8123 --watch

# Build immutable image
langgraph build -t support-agent:1.2.0 --config langgraph.json
```

### Example D: Offline Config Validation Script

See [code/01_langgraph_server.py](./code/01_langgraph_server.py) for a runnable pure-Python validator that verifies `langgraph.json` schema constraints, parses `module:symbol` entrypoints, checks required `.env` variables, builds safe CLI commands, and runs a complete startup preflight simulation.

## 11. Expected Output

> **Illustrative Expected Output:** `langgraph` and `langgraph-cli` are not preinstalled in this audit environment. Below is representative output when running `langgraph dev` in a configured project.

```text
>    Ready!
>
>    - API: http://127.0.0.1:2024
>    - Studio UI: https://smith.langchain.com/studio/?baseUrl=http://127.0.0.1:2024
>    - API Docs: http://127.0.0.1:2024/docs
>
>    Loaded graphs: ['support_agent', 'triage_agent']
>    Watching for file changes...
```

Running the offline script `python code/01_langgraph_server.py` directly in Python 3.14 prints verified preflight results with passing assertions (zero external packages required).

## 12. Real-World Applications

- **Enterprise Copilots:** Serving specialized graphs (`hr_bot`, `it_helpdesk`, `sql_analyst`) from one managed container image with separate `graph_id` routes.
- **Human-in-the-Loop Approval Backends:** Pausing refund or deployment workflows via `interrupt()` for hours or days until a manager approves through the API.
- **Interactive Studio QA:** Letting product managers inspect live execution traces and replay historical checkpoints against a staging server URL.

## 13. Advantages & Limitations

### Advantages
- Turnkey persistence, queuing, streaming, scheduling, and Studio compatibility.
- Clean separation between graph authoring and distributed serving infrastructure.
- First-class support for both sync and async graph factories and multi-graph hosting.

### Limitations
- **Opinionated stack:** Customizing deep internal queue semantics or non-Postgres databases requires self-hosting a custom FastAPI service or enterprise adapters.
- **Blocking I/O sensitivity:** Synchronous I/O inside async nodes blocks the ASGI event loop in `langgraph dev` (caught by `blockbuster` unless `--allow-blocking` is set).
- **Licensing considerations:** Self-hosted production images of the official LangGraph Server have commercial/license requirements (`LANGSMITH_API_KEY` / enterprise license), whereas the `langgraph` library itself is MIT-licensed.

## 14. Common Mistakes & Troubleshooting

| Symptom | Root Cause | Fix |
| :--- | :--- | :--- |
| `ValueError: Graph cannot have a custom checkpointer` | `MemorySaver()` left inside `builder.compile()` | Compile with `builder.compile()` and let the server inject persistence. |
| `BlockingError` inside `langgraph dev` | Sync HTTP (`requests.get`) or `time.sleep()` called inside `async def` node | Switch to `httpx.AsyncClient` / `await asyncio.sleep()`, or run sync work in `asyncio.to_thread()`. |
| `ModuleNotFoundError` on `langgraph up` | Local helper package missing from `dependencies` | Add `"."` or `"./libs/shared"` to `dependencies` and ensure `pyproject.toml` exposes packages properly. |
| `python_version` rejected | Specified `"3.10"` or `"3.12.1"` | Use `"major.minor"` format with version `>= 3.11` (e.g., `"3.12"`). |
| `.env` ignored in Docker | Relative path mismatch or missing from build context | Keep `langgraph.json` at repo root and never bake production secrets into the image. |

## 15. Best Practices

1. **Always validate `langgraph.json` in CI** before calling `langgraph build`.
2. **Use `wolfi` for production `image_distro`** when compatible with your Python wheels to minimize CVE surface area.
3. **Never call `load_dotenv()` inside graph modules** — let the server inject runtime environment variables cleanly.
4. **Always test with `langgraph up` before deploying:** `langgraph dev` hides serialization bugs (non-msgpack-safe state objects) and Postgres concurrency issues.
5. **Pin exact major/minor versions** in `pyproject.toml` and `python_version`.
6. **Keep nodes non-blocking** so SSE streams remain responsive under concurrent load.

## 16. Comparison with Related Concepts

| Feature | `langgraph dev` | `langgraph up` | Custom FastAPI Wrapper |
| :--- | :--- | :--- | :--- |
| **Requires Docker** | No | Yes | Optional |
| **Persistence** | Local in-memory / pickle | PostgreSQL | Manual (`AsyncPostgresSaver`) |
| **Task Queue & Background Runs** | In-process queue | Redis + Worker pool | Manual (Celery / ARQ / Temporal) |
| **LangSmith Studio Support** | Built-in | Built-in | Not automatic |
| **Best For** | Inner-loop dev & debugging | Pre-prod parity testing | Full custom infra / OSS-only control |

## 17. Key Takeaways

- `langgraph.json` is the single declarative source of truth for graphs, dependencies, Python/Node versions, persistence policies, auth, and HTTP extensions.
- Omit `MemorySaver()` in server-hosted graphs so the runtime can manage durable checkpointing and store injection.
- Use `langgraph dev` for fast iteration, `langgraph up` to catch Postgres/Redis/serialization bugs, and `langgraph build` for immutable deployment images.
- Keep nodes async-safe and JSON/msgpack-serializable so runs survive restarts and horizontal worker handoffs.

## 18. Interview Questions & Answers

**Q1: Why should a graph exported for LangGraph Server omit `checkpointer=MemorySaver()`?**
*A:* The server manages durable persistence across replicas, background workers, and restarts by injecting its own checkpointer (PostgreSQL in production, local persistent pickle in `langgraph dev`). Passing `MemorySaver()` prevents distributed state sharing and triggers server validation errors.

**Q2: What is the difference between `langgraph dev` and `langgraph up`?**
*A:* `langgraph dev` runs a lightweight in-memory server with hot reload and zero Docker requirement, ideal for rapid iteration. `langgraph up` launches Docker Compose with the Agent Server, PostgreSQL, and Redis, surfacing real serialization, migration, concurrency, and network issues before production.

**Q3: When would you export a graph factory (`make_graph(config)`) instead of a static compiled graph object?**
*A:* When graph topology, tool bindings, model selection, or middleware depend on runtime configuration (such as tenant feature flags or per-environment settings) that cannot be resolved safely at module import time.

**Q4: Why does `langgraph dev` fail on synchronous `requests.get()` inside an async node?**
*A:* `langgraph dev` enables blocking-call detection (Blockbuster) because blocking the ASGI event loop stalls every concurrent request, SSE stream, and health check handled by that worker process. Converting calls to async (`httpx.AsyncClient`) or offloading via `asyncio.to_thread()` preserves concurrency.

**Q5: What advantage does `"image_distro": "wolfi"` provide over `"debian"` in `langgraph.json`?**
*A:* Wolfi is a minimal, security-hardened Linux distro designed for containers, resulting in smaller image sizes, faster cold starts/pulls, and significantly fewer OS-level CVEs compared to a full Debian base image.

**Q6: How do `auth` and `http` keys in `langgraph.json` extend the server without forking it?**
*A:* `auth.path` registers authorization handlers (via `langgraph_sdk.Auth`) that enforce per-user/tenant ownership on threads, assistants, runs, and store namespaces. `http.app` mounts custom Starlette/FastAPI routes (such as webhooks or domain endpoints) alongside the standard Agent Protocol endpoints.

## 19. Official Documentation & References

- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
