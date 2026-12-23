# Notes — Docker Integration

> Module: **13 — LangGraph Deployment** | Lesson: **05**

---

## 1. Introduction

"It worked in `langgraph dev`" is the agent-engineering cousin of "it worked on my laptop." In-memory dev mode masks missing native libraries (like `libpq`, `poppler`, or `ffmpeg`), non-serializable state objects, PostgreSQL connection timeouts, and Redis pub/sub behavior. **Docker Integration** packages your graph and runtime dependencies into an immutable container image and tests it against real PostgreSQL and Redis containers before it ever reaches production.

## 2. What Is the Concept?

LangGraph's Docker workflow centers on three `langgraph-cli` commands:

1. **`langgraph up`** — builds the image and launches a Docker Compose stack (`langgraph-api` + `langgraph-postgres` + `langgraph-redis`).
2. **`langgraph build -t <name>:<tag>`** — produces a standalone OCI image ready to push to ECR, GCR/Artifact Registry, or GHCR.
3. **`langgraph dockerfile <path>`** — emits the exact generated `Dockerfile` (and optional `docker-compose.yml`) so security teams can audit, scan, or customize CI/CD pipelines.

The base image comes from LangChain's maintained Agent Server images selected by `image_distro` (`"wolfi"`, `"bookworm"`, or `"debian"`), while `dockerfile_lines` lets you append minimal OS-level instructions.

## 3. Why It Is Important

- **Parity with production:** Catches msgpack/JSON serialization issues, Postgres schema migrations, and Redis queuing errors locally.
- **Supply-chain security:** Hardened minimal images (`wolfi`), non-root execution, and `.dockerignore` hygiene sharply reduce container CVEs and secret leaks.
- **Reproducible rollouts:** Immutable SHA- or semver-tagged images let Kubernetes/ECS roll back in seconds if a release misbehaves.
- **Team onboarding:** One `docker compose up` boots an identical environment for every engineer.

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`image_distro`** | Base OS flavor in `langgraph.json`: `"wolfi"` (minimal hardened), `"bookworm"` (Debian 12 slim), or `"debian"`. |
| **`dockerfile_lines`** | Array of extra Dockerfile commands appended during generation (e.g., OS package installs). |
| **Multi-Stage Build** | Building wheels/assets in a builder stage and copying only runtime artifacts into a slim final image. |
| **`.dockerignore`** | Excludes `.env`, `.git`, `__pycache__`, notebooks, and keys from the Docker build context. |
| **`pgvector`** | PostgreSQL extension enabling semantic vector search inside LangGraph's `BaseStore`. |
| **`service_healthy`** | Compose `depends_on` condition ensuring Postgres & Redis accept connections before the API server boots. |
| **Non-Root Container** | Running the process as an unprivileged UID (e.g., `1001`) instead of `root` to contain blast radius. |

## 5. How It Works Internally

1. **Manifest Compilation:** `langgraph build` reads `langgraph.json`, resolves `dependencies` (local packages + `pyproject.toml`/`requirements.txt`), and generates build layers installing Python dependencies on top of the selected `langgraph-api` base image.
2. **Environment Injection (NOT baking):** `langgraph.json`'s `"env": ".env"` is loaded at **container runtime** by `langgraph up` / Compose `env_file`—never `COPY`'d into image layers.
3. **Compose Boot Sequence:**
   - `langgraph-postgres` boots, runs `pg_isready` health check, persists data in a named volume.
   - `langgraph-redis` boots and passes `redis-cli ping`.
   - `langgraph-api` waits for both services to report `healthy`, executes idempotent Postgres migrations, loads graph modules, and exposes port `8000` (mapped to `8123` on host by default).
4. **Live Reload (`--watch`):** `langgraph up --watch` mounts local source files into the container so edits trigger server reloads without full image rebuilds.

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    subgraph Host["Host / CI Runner"]
        SRC["Project + langgraph.json + .dockerignore"]
        CLI["langgraph build / dockerfile"]
    end

    subgraph Compose["Docker Compose Network (langgraph-net)"]
        API["langgraph-api (non-root, port 8000 -> 8123)"]
        PG[("langgraph-postgres (pgvector/pg16, vol)")]
        RD[("langgraph-redis (redis:7-alpine)")]
    end

    SRC --> CLI --> API
    API -- "depends_on: service_healthy (POSTGRES_URI)" --> PG
    API -- "depends_on: service_healthy (REDIS_URI)" --> RD
    CLIENT["Host Client / Studio"] -- "HTTP/SSE :8123" --> API
```

## 7. Important APIs, Classes, Methods & Parameters

### Core Container Environment Variables

| Variable | Example | Purpose |
| :--- | :--- | :--- |
| `POSTGRES_URI` | `postgresql://postgres:postgres@langgraph-postgres:5432/postgres?sslmode=disable` | Durable checkpointer, threads, assistants, crons, and store database. |
| `REDIS_URI` | `redis://langgraph-redis:6379` | Background run queue and cross-replica SSE pub/sub broker. |
| `LANGSMITH_API_KEY` | *(injected from secret manager)* | Required for self-hosted license check (if applicable) and LangSmith tracing. |
| `DATABASE_POOL_MAX_SIZE` | `20` | Bounds Postgres connections per replica. |
| `N_JOBS_PER_WORKER` | `10` | Max concurrent runs handled by each worker process. |

### `langgraph` Docker CLI Reference

| Command | Purpose |
| :--- | :--- |
| `langgraph up --port 8123 --watch` | Boot full local stack with hot watch mode. |
| `langgraph build -t registry/my-agent:1.4.0 --platform linux/amd64` | Build cross-architecture production image. |
| `langgraph dockerfile Dockerfile --add-docker-compose` | Export generated `Dockerfile` and `docker-compose.yml`. |
| `langgraph up --docker-compose extra-compose.yml` | Merge custom services (e.g., Qdrant, mock SMTP, OTel collector). |

## 8. Syntax & Code Explanations

### Recommended `.dockerignore`

```text
.git
.env
.env.*
!.env.example
__pycache__/
*.pyc
.venv/
.pytest_cache/
notebooks/
*.md
```

**Why this matters:** Docker sends the entire build context to the daemon. Omitting `.env` prevents secrets from leaking into cached layers, and excluding `.venv/` / `.git/` cuts build times dramatically.

### `langgraph.json` Docker Snippet

```json
{
  "python_version": "3.12",
  "image_distro": "wolfi",
  "dependencies": ["."],
  "graphs": {
    "research_agent": "./src/agent.py:graph"
  },
  "dockerfile_lines": [
    "USER root",
    "RUN apk add --no-cache poppler-utils",
    "USER 1001"
  ]
}
```

## 9. Step-by-Step Implementation

1. **Create `.dockerignore`** at repo root before running your first build.
2. **Switch `image_distro` to `"wolfi"`** (or `"bookworm"` if a C-extension wheel requires glibc).
3. **Export and review the Dockerfile** with `langgraph dockerfile Dockerfile` for security/compliance sign-off.
4. **Build with a pinned semver or git-SHA tag** (`my-agent:1.2.0`, never `:latest` in production).
5. **Test locally with `docker compose up`** verifying `/ok` health check, Postgres persistence across `restart`, and Redis pub/sub streaming.
6. **Scan the image in CI** (e.g., Trivy / Grype / Snyk) before pushing to your container registry.

## 10. Practical Examples

### Example A: Production-Parity `docker-compose.yml`

```yaml
services:
  langgraph-postgres:
    image: pgvector/pgvector:pg16
    environment:
      POSTGRES_DB: langgraph
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-localdevonly}
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres -d langgraph"]
      interval: 5s
      timeout: 3s
      retries: 10

  langgraph-redis:
    image: redis:7.4-alpine
    command: ["redis-server", "--appendonly", "yes"]
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 3s
      retries: 10

  langgraph-api:
    image: my-agent:1.2.0
    depends_on:
      langgraph-postgres:
        condition: service_healthy
      langgraph-redis:
        condition: service_healthy
    env_file:
      - .env
    environment:
      POSTGRES_URI: postgresql://postgres:${POSTGRES_PASSWORD:-localdevonly}@langgraph-postgres:5432/langgraph?sslmode=disable
      REDIS_URI: redis://langgraph-redis:6379
      N_JOBS_PER_WORKER: "10"
    ports:
      - "8123:8000"
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/ok')"]
      interval: 10s
      timeout: 5s
      retries: 5

volumes:
  pgdata:
```

### Example B: Hardened Multi-Stage Custom Wrapper Dockerfile (if needed for OSS FastAPI)

```dockerfile
FROM python:3.12-slim AS builder
WORKDIR /build
COPY pyproject.toml uv.lock* ./
RUN pip install --no-cache-dir --prefix=/install .

FROM python:3.12-slim AS runtime
RUN groupadd -g 1001 app && useradd -u 1001 -g app -s /bin/sh -m app
WORKDIR /app
COPY --from=builder /install /usr/local
COPY --chown=app:app src ./src
USER 1001
EXPOSE 8000
CMD ["uvicorn", "src.server:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Example C: Offline Dockerfile & Compose Linter

See [code/01_docker_integration.py](./code/01_docker_integration.py) for a runnable pure-Python generator and security linter checking unpinned `:latest` tags, `COPY .env`, root runtime users, missing healthchecks, and missing `service_healthy` dependencies.

## 11. Expected Output

> **Illustrative Expected Output:** Docker and `langgraph-cli` are not run in this offline audit environment. Below is representative output from `docker compose ps` after booting the stack.

```text
NAME                   IMAGE                   STATUS                   PORTS
langgraph-api          my-agent:1.2.0          Up 28 seconds (healthy)  0.0.0.0:8123->8000/tcp
langgraph-postgres     pgvector/pgvector:pg16  Up 34 seconds (healthy)  5432/tcp
langgraph-redis        redis:7.4-alpine        Up 34 seconds (healthy)  6379/tcp
```

Running `python code/01_docker_integration.py` generates valid Dockerfile/Compose snippets and runs linter assertions offline.

## 12. Real-World Applications

- **Air-Gapped / VPC Deployments:** Exporting the Dockerfile via `langgraph dockerfile`, mirroring packages to an internal PyPI/artifactory, and deploying inside private EKS/GKE clusters.
- **Document Processing Agents:** Installing `poppler-utils` or `tesseract` cleanly via `dockerfile_lines` inside reproducible containers.
- **CI Integration Tests:** Spinning up ephemeral Postgres + Redis + Agent Server containers in GitHub Actions to run end-to-end streaming and checkpoint tests on every PR.

## 13. Advantages & Limitations

### Advantages
- Consistent runtime across developer machines, CI, staging, and production.
- Built-in Postgres/Redis health orchestration mirrors real managed deployments.
- Wolfi images minimize attack surface and image pull latency.

### Limitations
- **Architecture mismatch (`arm64` vs `amd64`):** Building on Apple Silicon Macs without `--platform linux/amd64` can produce images that fail on x86 cloud nodes.
- **Container image bloat:** Heavy ML libraries (PyTorch, OCR models) can balloon images past 4 GB and slow autoscaling cold starts; move heavy inference to dedicated model services where possible.
- **Local Docker resource overhead:** Running Postgres + Redis + Agent Server consumes more RAM/CPU than `langgraph dev`.

## 14. Common Mistakes & Troubleshooting

| Symptom | Root Cause | Fix |
| :--- | :--- | :--- |
| `.env` secrets visible via `docker history` | Missing `.env` in `.dockerignore` or `COPY . .` | Add `.env*` to `.dockerignore` and inject secrets only at runtime. |
| `exec format error` on cloud deploy | Image built on `arm64` laptop deployed to `amd64` cluster | Build with `--platform linux/amd64` (or multi-arch `buildx`). |
| Server crashes on boot with `ConnectionRefusedError: 5432` | Container started before Postgres finished initializing | Add `healthcheck` + `depends_on: condition: service_healthy`. |
| `apt-get` fails on `wolfi` image | Wolfi uses `apk`, not Debian's `apt-get` | Use `apk add --no-cache <pkg>` on `wolfi`, or switch to `bookworm`. |
| Checkpoints vanish on `docker compose down -v` | `-v` flag deletes named volumes | Use `docker compose down` (no `-v`) when preserving local DB data. |

## 15. Best Practices

1. **Pin every image tag** (`pgvector/pgvector:pg16`, `redis:7.4-alpine`, `my-agent:1.2.0`)—never ship `:latest`.
2. **Always drop back to a non-root `USER`** at the end of `dockerfile_lines`.
3. **Use `langgraph dockerfile` in security-regulated orgs** so SBOM and CVE scanners inspect exact layers.
4. **Never embed secrets via `ENV` or `ARG`**—Docker stores build args in image metadata.
5. **Configure container healthchecks using `/ok`** (not just TCP port open).

## 16. Comparison with Related Concepts

| Option | Isolation | DB/Queue Parity | Pull/Boot Speed | Best For |
| :--- | :--- | :--- | :--- | :--- |
| **`wolfi` image** | High (minimal packages) | Full | Fast (small size) | Hardened production clusters |
| **`bookworm` image** | Standard Debian slim | Full | Moderate | Native glibc wheels / system libs |
| **`langgraph dev`** | Process-local venv | In-memory only | Instant | Inner-loop graph development |

## 17. Key Takeaways

- Use `langgraph up` to catch Postgres, Redis, serialization, and OS-library issues before production.
- Exclude `.env` via `.dockerignore`, run as non-root, pin tags, and prefer `image_distro: "wolfi"`.
- Gate `langgraph-api` startup on `service_healthy` for both PostgreSQL (`pgvector`) and Redis.
- Build explicitly for your target CPU architecture (`--platform linux/amd64` or multi-arch).

## 18. Interview Questions & Answers

**Q1: Why should you never put `.env` secrets inside a Dockerfile `ENV`, `ARG`, or `COPY` instruction?**
*A:* `ENV`, `COPY`, and even `ARG` values are baked into image layers or history metadata readable by anyone with image-pull access via `docker history` or `docker inspect`. Secrets must always be injected dynamically at container runtime from a secret manager or `env_file`.

**Q2: What is the difference between `depends_on: [postgres]` and `depends_on: postgres: {condition: service_healthy}`?**
*A:* Plain `depends_on` only waits until the Postgres container *process starts*, which is seconds before the database finishes recovery and listens on port 5432. `service_healthy` waits until the configured `pg_isready` health check succeeds, preventing startup crash loops.

**Q3: Why does a Docker image built on an M-series Mac often crash with `exec format error` on AWS ECS/EKS?**
*A:* M-series Macs build `linux/arm64` images by default, while standard x86 cloud nodes expect `linux/amd64`. Passing `--platform linux/amd64` (or building multi-arch images via `docker buildx`) resolves the mismatch.

**Q4: When would you pick `"image_distro": "bookworm"` over `"wolfi"`?**
*A:* When your agent depends on Python wheels or OS libraries that require glibc or Debian-specific `apt` packages unavailable on Wolfi's `apk` repositories. Otherwise, `"wolfi"` is preferred for its smaller footprint and lower CVE count.

**Q5: Why is `pgvector/pgvector:pg16` used instead of stock `postgres:16` in LangGraph Compose stacks?**
*A:* Semantic search in LangGraph's `BaseStore` stores and queries vector embeddings in PostgreSQL using the `pgvector` extension, which is preinstalled in the `pgvector/pgvector` image.

## 19. Official Documentation & References

- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
