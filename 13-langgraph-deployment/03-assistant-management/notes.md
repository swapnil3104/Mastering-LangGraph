# Notes — Assistant Management

> Module: **13 — LangGraph Deployment** | Lesson: **03**

---

## 1. Introduction

Shipping a new Docker image every time a product manager adjusts a system prompt, switches a model from `gpt-4o-mini` to a stronger tier, or customizes tool access for an enterprise tenant slows iteration to a crawl. **Assistant Management** in LangGraph Server solves this by decoupling **graph code** (redeployed rarely) from **versioned assistant configurations** (updated, audited, and rolled back instantaneously via API).

## 2. What Is the Concept?

An **Assistant** is a durable database record binding a `graph_id` (declared in `langgraph.json`) to a specific configuration snapshot: `config`, `context`, `metadata`, `name`, and `description`. Every time the server boots, it automatically creates a default assistant for each `graph_id` (addressable directly by the `graph_id` string). Teams can then create any number of specialized assistants referencing the same `graph_id`.

Every mutation via `PATCH /assistants/{assistant_id}` appends a **new immutable version** (`version = N + 1`) rather than overwriting history in place. Production callers target the assistant's `assistant_id` (resolving to the current `latest` version) or pin an explicit historical version for reproducibility and A/B testing.

## 3. Why It Is Important

- **One deployment, many agents:** Serve HR, Legal, Billing, and Tier-1 Support personas off one `support_graph` image—cutting compute waste and deployment sprawl.
- **Instant, zero-build rollbacks:** If a prompt tweak in `v7` degrades answer quality, `assistants.set_latest(assistant_id, version=6)` reverts traffic immediately without rebuilding containers.
- **Full auditability:** Regulated teams can prove exactly which system prompt, temperature, and model served a given run months ago.
- **Self-describing contracts:** Exposing `/schemas` per assistant lets UIs build dynamic settings forms directly from Python TypedDict/Pydantic definitions.

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`graph_id`** | Key in `langgraph.json`'s `graphs` map referencing compiled code topology. |
| **Default Assistant** | Auto-generated assistant created on server boot for every `graph_id` (deterministic UUID, also usable by `graph_id` alias). |
| **`assistant_id`** | UUID identifying a logical assistant across all of its versions. |
| **Assistant Version** | Monotonically increasing integer (`1, 2, 3, ...`) storing an immutable snapshot of `config`, `context`, `metadata`, `name`, and `description`. |
| **`context` / `context_schema`** | LangGraph `>=1.0.0` typed static runtime context (e.g., `system_prompt`, `model_name`, `tenant_tier`) passed to nodes via `Runtime[Context]`. |
| **`config["configurable"]`** | Legacy/general LangChain runnable configuration dict still supported alongside `context`. |
| **`if_exists`** | Create behavior when `assistant_id` already exists (`"raise"` or `"do_nothing"` for idempotent startup seeding). |

## 5. How It Works Internally

1. **Startup Sync:** On server start, LangGraph Server registers one default assistant per `graph_id` if absent (with `metadata={"created_by": "system"}`).
2. **Immutable Version Ledger:** Internally, PostgreSQL stores assistant records in an `assistant` table (pointing to current `version`) and an append-only `assistant_versions` table keyed by `(assistant_id, version)`.
3. **Update Flow (`PATCH /assistants/{id}`):** Updates insert a new row in `assistant_versions` with `max_version + 1` and advance the parent pointer atomically inside a transaction.
4. **Rollback Flow (`POST /assistants/{id}/latest`):** Changes the parent assistant's active version pointer to an older existing version number—no rows are deleted or mutated.
5. **Run Resolution:** When a run is created with `assistant_id` (and optional version pinning via assistant lookup), the server merges the assistant's persisted `config`/`context` with any per-run overrides (per-run keys win).

## 6. Architecture & Execution Flow

```mermaid
flowchart TB
    G["Graph Code (langgraph.json: 'support_graph')"]
    G --> A1["Assistant: 'billing-bot' (uuid-1)"]
    G --> A2["Assistant: 'enterprise-vip' (uuid-2)"]

    subgraph Versions["Immutable Version Ledger (assistant_versions)"]
        V1["v1: model=mini, prompt='v1'"]
        V2["v2: model=mini, prompt='v2'"]
        V3["v3: model=pro, prompt='v3'"]
    end

    A1 --> V1
    A1 --> V2
    A1 --> V3
    PTR["Active Pointer: version = 2 (after rollback)"] -.-> V2

    RUN["POST /threads/{id}/runs (assistant_id='uuid-1')"] --> PTR
    PTR --> EXEC["Worker merges assistant config + per-run overrides"]
```

## 7. Important APIs, Classes, Methods & Parameters

### Assistant CRUD & Versioning API (`langgraph-sdk`)

| SDK Method | HTTP Endpoint | Purpose |
| :--- | :--- | :--- |
| `client.assistants.create(graph_id, ...)` | `POST /assistants` | Create a new assistant (`assistant_id`, `config`, `context`, `metadata`, `name`, `description`, `if_exists`). |
| `client.assistants.get(assistant_id)` | `GET /assistants/{id}` | Fetch active version of an assistant. |
| `client.assistants.update(assistant_id, ...)` | `PATCH /assistants/{id}` | Append a new immutable version and point `latest` to it. |
| `client.assistants.get_versions(assistant_id)` | `POST /assistants/{id}/versions` | List historical versions (paginated via `limit`/`offset`). |
| `client.assistants.set_latest(assistant_id, version)` | `POST /assistants/{id}/latest` | Atomically switch the active version pointer (instant rollback). |
| `client.assistants.search(...)` | `POST /assistants/search` | Query by `graph_id`, `metadata`, `name`, `limit`, `offset`, `sort_by`, `sort_order`. |
| `client.assistants.get_schemas(assistant_id)` | `GET /assistants/{id}/schemas` | Retrieve JSON schemas (`input_schema`, `output_schema`, `state_schema`, `config_schema`, `context_schema`). |
| `client.assistants.get_graph(assistant_id, xray=...)` | `GET /assistants/{id}/graph` | Fetch drawable graph nodes and edges (expand subgraphs with `xray=True`). |
| `client.assistants.delete(assistant_id)` | `DELETE /assistants/{id}` | Delete an assistant (does not delete existing historical thread checkpoints). |

## 8. Syntax & Code Explanations

### Defining a Configurable Graph with `context_schema` (`langgraph>=1.0.0`)

```python
from dataclasses import dataclass
from typing import Annotated, TypedDict
from langchain_core.messages import AnyMessage, AIMessage
from langgraph.graph import StateGraph, START, END, add_messages
from langgraph.runtime import Runtime


@dataclass
class SupportContext:
    system_prompt: str = "You are a helpful support agent."
    model_name: str = "gpt-4o-mini"
    max_retries: int = 2


class State(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]


def reply(state: State, runtime: Runtime[SupportContext]) -> dict:
    ctx = runtime.context
    # Uses assistant-level context merged with any per-run overrides
    return {"messages": [AIMessage(content=f"[{ctx.model_name}] {ctx.system_prompt}")]}


builder = StateGraph(State, context_schema=SupportContext)
builder.add_node("reply", reply)
builder.add_edge(START, "reply")
builder.add_edge("reply", END)
graph = builder.compile()
```

### Idempotent Assistant Seeding & Versioning

```python
assistant = await client.assistants.create(
    graph_id="support_graph",
    assistant_id="11111111-1111-1111-1111-111111111111",
    name="Billing Specialist",
    description="Handles invoices, refunds, and chargebacks.",
    context={"system_prompt": "Focus strictly on billing policies.", "model_name": "gpt-4o-mini"},
    metadata={"tenant_id": "acme", "team": "finance", "env": "prod"},
    if_exists="do_nothing",
)
```

Using `if_exists="do_nothing"` with a deterministic UUID makes CI/CD seed scripts safe to re-run on every deploy.

## 9. Step-by-Step Implementation

1. **Design a single parameterized graph** exposing adjustable fields via `context_schema` (or `config_schema` for legacy graphs).
2. **Define a metadata taxonomy** (e.g., `tenant_id`, `team`, `tier`, `channel`, `owner`) so `assistants.search()` stays predictable and indexable.
3. **Seed base assistants idempotently** in CI/CD with `if_exists="do_nothing"`.
4. **Roll out configuration changes** using `client.assistants.update()`—creating a new immutable version every time.
5. **Inspect versions & monitor KPIs** via `assistants.get_versions()` and LangSmith traces tagged with `assistant_id` and `assistant_version`.
6. **Roll back instantly** with `assistants.set_latest(assistant_id, version=previous_good)` if metrics regress.

## 10. Practical Examples

### Example A: Update → Inspect History → Rollback (`langgraph-sdk`)

```python
from langgraph_sdk import get_client


async def promote_and_rollback(assistant_id: str) -> None:
    client = get_client(url="http://127.0.0.1:2024")

    # v2: upgrade model and tweak prompt
    v2 = await client.assistants.update(
        assistant_id=assistant_id,
        context={"system_prompt": "Be concise and cite invoice IDs.", "model_name": "gpt-4o"},
        metadata={"release": "2026-01-canary"},
    )
    print("Promoted version:", v2["version"])

    # List immutable history
    versions = await client.assistants.get_versions(assistant_id)
    for row in versions:
        print(f"  v{row['version']} -> {row.get('context', {})}")

    # Emergency rollback to v1
    restored = await client.assistants.set_latest(assistant_id, version=1)
    print("Rolled back active version to:", restored["version"])
```

### Example B: Schema-Driven Frontend Discovery

```python
schemas = await client.assistants.get_schemas(assistant_id)
print("Input keys:", list(schemas["input_schema"].get("properties", {}).keys()))
print("Context keys:", list(schemas.get("context_schema", {}).get("properties", {}).keys()))
```

### Example C: Offline Versioned Assistant Registry

See [code/01_assistant_management.py](./code/01_assistant_management.py) for a runnable pure-Python registry demonstrating immutable version creation, `if_exists="do_nothing"` idempotency, deep config merging, `set_latest()` rollback, metadata search, and schema export.

## 11. Expected Output

> **Illustrative Expected Output:** `langgraph` and `langgraph-sdk` are not preinstalled in this audit environment. Below is representative output from `promote_and_rollback`.

```text
Promoted version: 2
  v2 -> {'system_prompt': 'Be concise and cite invoice IDs.', 'model_name': 'gpt-4o'}
  v1 -> {'system_prompt': 'Focus strictly on billing policies.', 'model_name': 'gpt-4o-mini'}
Rolled back active version to: 1
```

Running `python code/01_assistant_management.py` executes the full offline registry simulation with passing assertions.

## 12. Real-World Applications

- **No-Code Agent Studio for Internal Teams:** Business analysts edit prompts and enabled tool lists in an admin portal that calls `assistants.update()`, while platform engineers maintain the underlying graph code.
- **Enterprise White-Labeling:** SaaS platforms create one assistant per customer org sharing a single deployed graph, scoped by `metadata.tenant_id`.
- **A/B Testing Prompt Variants:** Running `variant_a` and `variant_b` assistants against identical graphs and comparing quality/cost metrics in LangSmith.

## 13. Advantages & Limitations

### Advantages
- Instant config updates and rollbacks without Docker rebuilds or container restarts.
- Complete immutable version audit trail.
- Clean reuse of compute across many specialized personas and tenants.

### Limitations
- **Configuration only—not arbitrary code:** Changing node topology, adding Python dependencies, or adding new tools still requires a code deployment.
- **Breaking schema changes:** Deploying a new graph image that removes a field stored in older assistant `context`/`config` can cause validation errors if active assistants aren't migrated.
- **Over-fragmentation risk:** Creating thousands of unindexed throwaway assistants per user (instead of storing user preferences in `BaseStore` / thread state) bloats `assistant_versions`.

## 14. Common Mistakes & Troubleshooting

| Symptom | Root Cause | Fix |
| :--- | :--- | :--- |
| Secrets leaked in `assistant.context` | Storing tenant API keys inside assistant config JSON | Store only secret **references/names**; fetch secrets from a vault at runtime. |
| Duplicate assistants created on every deploy | Calling `assistants.create()` without deterministic UUID or `if_exists="do_nothing"` | Pass stable UUIDs + `if_exists="do_nothing"` in seed scripts. |
| Deleting default assistant breaks clients | Calling `delete()` on an auto-created graph assistant | Keep system-created assistants intact; manage custom ones separately. |
| Per-run config silently overrides prompt | Unexpected merge precedence between assistant config and run payload | Enforce allow-listed override keys in `@auth.on.runs.create`. |

## 15. Best Practices

1. **Use assistants for personas/configs, NOT per-user state:** User profiles and facts belong in `BaseStore` or thread metadata, not thousands of assistant records.
2. **Never store raw credentials in `config` or `context`** — assistant JSON is visible to anyone with read access and logged in version history.
3. **Tag every version with `metadata` (`author`, `ticket`, `eval_score`)** so rollbacks have human context.
4. **Keep `context_schema` backwards-compatible** across releases (add optional fields with defaults before removing old ones).
5. **Enforce `@auth.on.assistants.*` hooks** in multi-tenant deployments so tenants cannot read or roll back each other's assistants.

## 16. Comparison with Related Concepts

| Concept | Lifespan | Mutability | Typical Cardinality | Stored What |
| :--- | :--- | :--- | :--- | :--- |
| **Graph (`graph_id`)** | Per deployment image | Replaced by CI/CD deploy | 1–10 per service | Compiled Python topology & nodes |
| **Assistant (`assistant_id`)** | Long-lived | Append-only versions | 5–500 per service | Persona config, prompt, model, metadata |
| **Thread (`thread_id`)** | Conversation / job | Checkpoint sequence | Millions | Messages, workflow state, interrupts |
| **Store Item** | Cross-thread memory | Upsert / TTL | Millions | User facts, preferences, embeddings |

## 17. Key Takeaways

- Graphs define **code topology**; assistants define **versioned configuration** bound to that graph.
- Every `assistants.update()` creates a new immutable version, enabling auditability and instant rollback via `set_latest()`.
- Use `context_schema` (`langgraph>=1.0.0`) and `get_schemas()` for strongly typed, self-describing assistant contracts.
- Keep secrets out of assistant JSON and reserve assistants for reusable configurations rather than per-user data.

## 18. Interview Questions & Answers

**Q1: How does an Assistant differ from a Graph in LangGraph Server?**
*A:* A Graph (`graph_id`) is the compiled Python code topology declared in `langgraph.json`. An Assistant (`assistant_id`) is a persisted, versioned database record binding that graph to specific configuration (`context`/`config`), metadata, name, and description—allowing many distinct agents to share one deployed graph.

**Q2: What happens internally when you call `client.assistants.update()`?**
*A:* Instead of overwriting the previous row, the server inserts a new immutable snapshot into the version ledger (`version = N + 1`) and atomically advances the assistant's active pointer to the new version.

**Q3: How do you safely roll back a bad prompt change in production?**
*A:* Call `client.assistants.set_latest(assistant_id, version=previous_version)`. This switches the active version pointer back to the known-good immutable snapshot immediately—no Docker rebuild or server restart needed.

**Q4: Why shouldn't you create one Assistant per end user in a B2C app with 100,000 users?**
*A:* Assistants are meant for reusable configurations (personas, tiers, tenant templates). Storing per-user state in assistants bloats the `assistant_versions` table and complicates schema migrations; use `BaseStore` namespaces or thread metadata for per-user preferences instead.

**Q5: What risk arises when evolving `context_schema` across deployments?**
*A:* Removing or renaming a required field can break existing assistant records stored in Postgres. Always evolve schemas additively (optional fields with sensible defaults), migrate assistant rows, and only remove deprecated fields in a later release.

**Q6: How does `if_exists="do_nothing"` help in CI/CD pipelines?**
*A:* When paired with deterministic UUIDs, it makes assistant-seeding scripts idempotent so repeated deployments don't create duplicate assistants or overwrite runtime updates made by operators.

## 19. Official Documentation & References

- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
