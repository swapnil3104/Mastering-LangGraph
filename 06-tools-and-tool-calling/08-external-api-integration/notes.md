# Notes — External API Integration

> Module: **06 — Tools & Tool Calling** | Lesson: **08 — External API Integration**

## 1. Introduction

Connecting an LLM directly to raw third-party REST APIs almost always fails in production. Raw API responses return megabytes of nested JSON metadata, require secret bearer tokens that must never enter prompts, fail intermittently with HTTP 429/503, and hang indefinitely if you forget timeouts.

Production LangGraph teams isolate external HTTP calls behind **thin, normalized, mockable API tool adapters**—or standardize shared integrations through **MCP (Model Context Protocol)** servers.

---

## 2. What Is the Concept?

**External API integration** in LangGraph is the pattern of wrapping HTTP/REST/GraphQL services inside hardened tools that:
1. Validate arguments with Pydantic before touching the network.
2. Inject credentials privately (from environment/secret manager or `ToolRuntime.context`—never from the LLM).
3. Enforce explicit **connect/read timeouts** and bounded retries for idempotent calls.
4. Translate HTTP errors (`401`, `404`, `429`, `5xx`) into clear, sanitized outcomes.
5. **Normalize** large JSON payloads into compact, model-friendly summaries (optionally placing full raw records in `ToolMessage.artifact`).

---

## 3. Why It Is Important

- **Reliability:** Prevents hung graph threads (`timeout=...`) and handles flaky APIs cleanly.
- **Token efficiency:** Trimming a 40 KB GitHub/Jira JSON response down to 300 bytes saves massive input token costs and sharpens LLM reasoning.
- **Security:** Keeps API keys, OAuth tokens, and private tenant headers strictly out of `tool_call_schema` and conversation history.
- **Testability:** Injecting a transport/handler abstraction lets CI tests run 100% offline in milliseconds with zero network flakiness.
- **Interoperability (MCP):** Adopting MCP lets multiple LangGraph apps, IDEs, and agents share the same tool servers without duplicating REST wrappers.

---

## 4. Core Concepts & Terminology

| Term | Description |
| :--- | :--- |
| **Transport / Handler Injection** | Passing an HTTP callable or mock transport (e.g., `httpx.MockTransport`) into your client so tests never hit the live internet. |
| **Response Normalization** | Mapping bulky raw JSON objects into minimal, domain-specific fields relevant to the LLM task. |
| **Timeout** | Explicit upper bound on network connect/read wait time (e.g., `timeout=5.0`). |
| **Rate Limiting (`429`)** | Provider signal telling clients to slow down; respect `Retry-After` headers when present. |
| **Idempotency Key** | Unique header (`Idempotency-Key`) ensuring retried `POST` requests execute at most once server-side. |
| **MCP (`langchain-mcp-adapters`)** | Open protocol exposing external tools/resources over stdio or Streamable HTTP; `MultiServerMCPClient` loads MCP tools directly as LangChain `BaseTool`s. |

---

## 5. How It Works Internally

A clean 3-layer integration keeps responsibilities separated:
1. **Tool Layer (`@tool` / `StructuredTool`):** Defines the LLM-facing schema, docstring, and returns normalized `(summary, artifact)`.
2. **Client / Adapter Layer:** Holds base URL, timeout, auth header injector, retry/rate-limit policy, and status-code translation.
3. **Transport Layer:** Real HTTP client (`httpx.Client` / `httpx.AsyncClient` or stdlib `urllib`) in production; deterministic in-memory mock handler in unit tests.

For **MCP integrations**, `langchain-mcp-adapters` dynamically fetches tool schemas from remote/local MCP servers via `MultiServerMCPClient`, wraps each MCP tool as a LangChain `BaseTool`, and plugs them straight into `ToolNode` or `create_agent`.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    LLM["Model Node\n(sees compact schema,\nNO API keys!)"] --> TN["ToolNode\n(validates args + injects context)"]
    TN --> AD["API Tool Adapter\n(normalizes response)"]
    AD --> CL["HTTP Client\n(Auth Header • Timeout • Retry)"]
    CL --> TR{"Transport"}
    TR -- "Production" --> EXT["External REST API\n(e.g., GitHub / Stripe / Jira)"]
    TR -- "Offline Tests" --> MOCK["Mock HTTP Handler\n(Deterministic JSON / 404 / 429)"]
    AD --> OUT["Compact ToolMessage.content\n+ Optional raw artifact"]
    OUT --> LLM
```

---

## 7. Important APIs, Classes, Methods & Parameters

### Custom REST Tool Wrapper
- `httpx.Client(base_url=..., timeout=5.0, transport=...)` (or `httpx.AsyncClient` for async graphs): supports `httpx.MockTransport` for seamless offline testing.
- `response_format="content_and_artifact"` on `@tool` to keep prompts lean while returning full API payloads to app code.
- `ToolRuntime` / `InjectedToolArg` for passing per-user OAuth tokens or tenant API URLs securely.

### MCP Integration (`langchain-mcp-adapters`)
```python
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain.agents import create_agent

client = MultiServerMCPClient(
    {
        "docs": {
            "transport": "streamable_http",
            "url": "https://example.com/mcp",
        }
    }
)
mcp_tools = await client.get_tools()
agent = create_agent(model="openai:gpt-4o-mini", tools=mcp_tools)
```
*(Illustrative snippet — requires `langchain-mcp-adapters` and a live MCP server; see [MCP Docs](https://docs.langchain.com/oss/python/langchain/mcp).)*

---

## 8. Syntax & Code Explanations

```python
from dataclasses import dataclass
from typing import Any, Protocol

@dataclass(frozen=True)
class MockResponse:
    status_code: int
    payload: dict[str, Any]
    headers: dict[str, str] | None = None

class HttpTransport(Protocol):
    def get(self, path: str, *, headers: dict[str, str], timeout: float) -> MockResponse: ...
```

By coding your API client against a small `HttpTransport` protocol (or `httpx.BaseTransport`), **production code and offline tests execute the exact same parsing, error translation, auth injection, and normalization logic**.

---

## 9. Step-by-Step Implementation

1. Define a minimal HTTP response/transport interface (or use `httpx.Client` with `transport=`).
2. Build an API client class enforcing:
   - explicit `timeout` on every request
   - `Authorization` header injected from private configuration (never LLM args)
   - explicit status-code handling (`200`, `401/403`, `404`, `429`, `5xx`)
   - idempotency keys on mutating `POST` operations
3. Write a **normalizer** picking only the 3–6 fields the LLM actually needs (e.g., `full_name`, `stars`, `open_issues`, `default_branch`).
4. Wrap the client method in a `@tool(response_format="content_and_artifact")` (or `StructuredTool`).
5. Write deterministic offline tests exercising `200`, `404`, `429`, and `500` responses plus verifying auth headers are never leaked into `tool_call_schema` or `ToolMessage.content`.

---

## 10. Practical Examples

See [code/01_external_api_integration.py](./code/01_external_api_integration.py). It implements:
- A clean `HttpTransport` protocol and `MockGitHubTransport` (zero network/API keys).
- `GitHubRepoClient` injecting `Authorization: Bearer ...` privately, enforcing `timeout=5.0`, and translating `404`, `429`, and `5xx` responses cleanly.
- A `content_and_artifact` tool (`github_get_repo_summary`) normalizing a bulky 15-field API JSON payload down to a 1-line LLM summary while preserving raw data in `ToolMessage.artifact`.
- A full `StateGraph` + `ToolNode` + `tools_condition` test proving end-to-end offline execution, plus assertions checking secret isolation and error handling.

---

## 11. Expected Output

> **Illustrative Output:** `langgraph` and `langchain` are not preinstalled in this audit environment. Running `python 06-tools-and-tool-calling/08-external-api-integration/code/01_external_api_integration.py` with `langgraph>=1.0.0` and `langchain>=1.0.0` produces:

```text
=== 1. Schema Security Check ===
LLM-visible properties: ['owner', 'repo']
Secret token leaked into schema? False

=== 2. Normalized API Tool Inside StateGraph ===
ToolMessage.content: 'langchain-ai/langgraph: 12345 stars, 42 open issues, branch=main'
ToolMessage.artifact keys: ['id', 'full_name', 'stargazers_count', 'open_issues_count', 'default_branch', 'owner_avatar_url', 'permissions']
Final AIMessage: Repo summary -> langchain-ai/langgraph: 12345 stars, 42 open issues, branch=main

=== 3. HTTP Error Translation (404 / 429) ===
404 result: Repository 'acme/missing' was not found (HTTP 404).
429 result: Rate limit exceeded (HTTP 429). Retry after 30s.
All assertions passed!
```

---

## 12. Real-World Applications

- **Developer productivity agents:** Query GitHub PRs, Linear/Jira issues, and PagerDuty incidents.
- **CRM & sales copilots:** Fetch normalized HubSpot/Salesforce account summaries and draft follow-ups.
- **E-commerce support:** Pull Shopify order details, FedEx tracking, and Zendesk ticket history.
- **Shared enterprise tool hubs:** Expose internal APIs once via MCP servers consumed across multiple LangGraph workflows.

---

## 13. Advantages & Limitations

### Advantages
- Dramatic token savings through response normalization.
- Fast, deterministic CI testing with mock HTTP transports.
- Strict separation between LLM inputs and private API credentials.
- Clean upgrade path to standardized MCP servers via `langchain-mcp-adapters`.

### Limitations
- **External SLA dependency:** Third-party downtime, schema changes, or strict rate limits directly impact agent latency and reliability.
- **Extra adapter code:** Each custom REST integration needs a small client/normalizer layer (which MCP can amortize across apps).
- **Pagination complexity:** List endpoints can return thousands of records—tools must cap `per_page` and expose safe pagination cursors rather than dumping everything into context.

---

## 14. Common Mistakes & Troubleshooting

1. **Passing raw `response.json()` directly to the LLM:** A single GitHub or Jira response can exceed 5,000 tokens of unused URLs and metadata. Always normalize fields explicitly.
2. **Omitting `timeout=` on HTTP calls:** A hanging upstream server blocks the worker thread or event loop indefinitely.
3. **Exposing `api_token` or `base_url` as LLM parameters:** Risks secret leakage, hallucinated keys, and **SSRF (Server-Side Request Forgery)** attacks if the LLM controls arbitrary URLs!
4. **Hitting live APIs in unit tests:** Slow, flaky, rate-limited, and requires CI secrets. Use transport injection (`MockTransport`).
5. **Allowing arbitrary URL fetching without allowlists:** If you build a web-fetch tool, validate scheme (`https`), block private IP ranges (localhost/metadata endpoints `169.254.169.254`), and cap response size.

---

## 15. Best Practices

- **Always set explicit `timeout`** (e.g., 3–10 seconds) and **cap response byte size**.
- **Normalize payloads** to the minimal fields the model needs; put raw objects in `artifact`.
- **Keep `base_url` and auth headers server-side** (never let the LLM control request host/URL or auth tokens).
- **Use `Idempotency-Key`** on mutating `POST` tools before enabling any retry policy.
- **Prefer MCP (`langchain-mcp-adapters`)** when multiple agents or teams need to consume the same external integration.

---

## 16. Comparison with Related Concepts

| Integration Pattern | Auth & Normalization Control | Sharing Across Apps | Best For |
| :--- | :--- | :--- | :--- |
| **Raw `requests.get` inside `@tool`** | Poor (hard to test/reuse) | Low | Throwaway prototypes only |
| **Layered API Client + Mock Transport** | Excellent | Medium (Python package) | Core app-specific REST APIs |
| **MCP Server (`langchain-mcp-adapters`)** | Excellent (centralized server) | Very High (protocol standard) | Reusable tools across many agents/clients |

---

## 17. Key Takeaways

- Wrap external APIs behind a **3-layer adapter** (tool schema → resilient client → mockable transport).
- Normalize noisy JSON into concise LLM summaries and store bulky payloads in `ToolMessage.artifact`.
- Guard every HTTP call with timeouts, status-code translation, SSRF protections, and private auth injection.
- Use `langchain-mcp-adapters` when standardizing shared tool integrations across teams and agents.

---

## 18. Interview Questions & Answers

**Q1: Why should you avoid returning raw `response.json()` straight from an API tool to the LLM?**
> **A:** Third-party REST payloads often contain dozens of nested URLs, internal IDs, and metadata fields irrelevant to the user's question. Passing them raw inflates token cost, raises latency, risks hitting context limits, and degrades reasoning accuracy. Normalize to only the relevant fields and put raw details in `ToolMessage.artifact` if app code needs them.

**Q2: What security risk occurs if a tool accepts an arbitrary `url: str` from the LLM?**
> **A:** **SSRF (Server-Side Request Forgery)**—a prompt injection can instruct the LLM to request internal URLs like `http://localhost:8080/admin` or cloud metadata endpoints (`http://169.254.169.254/...`). Always hardcode/allowlist `base_url` server-side and accept only constrained identifiers (e.g., `owner`, `repo`, `order_id`).

**Q3: How do you make external API tools fast and reliable to test in CI?**
> **A:** Inject a transport abstraction (like `httpx.MockTransport` or a tiny `HttpTransport` protocol) into your API client. Unit tests run the real normalization, auth-injection, and status-handling code against deterministic offline responses (`200`, `404`, `429`, `500`).

**Q4: How should an API tool handle HTTP `429 Too Many Requests`?**
> **A:** Parse the `Retry-After` header if present. For idempotent reads within a small wait budget, wait and retry a bounded number of times; otherwise return a sanitized `ToolMessage(status="error")` telling the model/user that the rate limit was hit and when to retry.

**Q5: When should you use MCP (`langchain-mcp-adapters`) instead of writing custom `@tool` REST wrappers?**
> **A:** Use MCP when integrating standardized or multi-consumer tool servers (GitHub, Slack, docs, internal platform tools) shared across multiple LangGraph agents, IDEs, or teams. Custom `@tool` wrappers remain ideal for lightweight, app-specific business logic that requires tight in-process access to `ToolRuntime` state.

---

## 19. Official Documentation & References

- [LangChain MCP Documentation](https://docs.langchain.com/oss/python/langchain/mcp)
- [LangChain Tools Guide](https://docs.langchain.com/oss/python/langchain/tools)
- [LangChain Agents Guide](https://docs.langchain.com/oss/python/langchain/agents)
- [LangGraph Graph API Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain MCP Adapters GitHub](https://github.com/langchain-ai/langchain-mcp-adapters)
