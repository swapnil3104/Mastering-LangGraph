# Notes — Error Handling

> Module: **05 — LLM Integration** | Lesson: **08 — Error Handling**

## 1. Introduction

LLM APIs behave very differently from local CPU calls: latency spikes unpredictably, cloud vendors throttle traffic with HTTP `429`, streaming connections drop mid-token, and malformed payloads trigger validation errors. Treating every exception with a bare `try/except: pass` hides critical bugs, while letting raw exceptions crash your entire graph destroys user trust. Layered error handling keeps your LangGraph pipelines resilient and debuggable.

## 2. What Is the Concept

**LLM Error Handling** combines four complementary defenses inside LangGraph:

1. **Explicit Timeouts:** Never wait indefinitely on a hung provider socket.
2. **Targeted Retries with Backoff & Jitter:** Automatically retry *only transient* errors using LangGraph's `RetryPolicy` (or `with_retry()`).
3. **Model / Provider Fallbacks:** Fail over to a secondary model/provider using `.with_fallbacks([...])` when the primary remains unavailable.
4. **Graceful Degradation & Error Routing:** Catch unrecoverable or semantic failures cleanly, record structured diagnostics (strings, not raw exception objects), and route to a safe fallback response or human queue.

## 3. Why It Is Important

- **High Availability:** Cloud LLM APIs routinely have brief regional blips; retries + cross-provider fallbacks maintain uptime.
- **Cost & Storm Protection:** Retrying a `401 Unauthorized` or `400 Bad Request` wastes time and quota; retrying without jitter causes "thundering herd" storms during outages.
- **Debuggability:** Recording `error_type`, `attempts`, and `fallback_used` inside graph state gives ops teams instant visibility.

## 4. Core Concepts & Terminology

| Error Category | Examples | Should Retry? | Recommended Action |
| :--- | :--- | :---: | :--- |
| **Transient / Rate Limit** | HTTP `429`, `500`, `502`, `503`, `504`, `TimeoutError` | **Yes** | Exponential backoff + jitter, then fallback provider |
| **Auth / Config Error** | HTTP `401`, `403`, missing API key | **No** | Fail fast, alert ops immediately |
| **Invalid Request** | HTTP `400`, `context_length_exceeded` | **No (same input)** | Trim context or fix payload; don't blind-retry |
| **Output / Schema Error** | Pydantic `ValidationError`, malformed JSON | **Repair loop** | Feed validation error back (bounded 1–2 attempts) |
| **Safety / Refusal** | Content-filter block | **No** | Route to safe policy message or human review |

## 5. How It Works Internally

- **LangGraph `RetryPolicy`:** Attached per node via `builder.add_node("llm", fn, retry_policy=RetryPolicy(...))`. When the node raises an exception matching `retry_on`, LangGraph waits `min(max_interval, initial_interval * backoff_factor ** attempt)` (plus random jitter when enabled) and re-runs the **entire node** up to `max_attempts` times.
- **`model.with_fallbacks([backup])`:** Wraps a Runnable so if the primary raises an exception (after its own retries), LangChain automatically invokes the fallback Runnable(s) in order with the same input messages.
- **Important Interaction:** Disable excessive built-in SDK retries (e.g., set `max_retries=0` or `1` on `ChatOpenAI`) when layering LangGraph `RetryPolicy` + `with_fallbacks()` so you don't accidentally multiply retries (3 SDK × 3 node × 2 fallback = 18 calls!).

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    START(["START"]) --> NODE["llm_node<br/>(RetryPolicy: transient errors only)"]
    NODE -->|"Transient 429/503<br/>(attempts left)"| WAIT["Exponential Backoff + Jitter"]
    WAIT --> NODE
    NODE -->|"Primary exhausted"| FB["with_fallbacks()<br/>(Backup model / provider)"]
    FB -->|"Success"| OK["Return AIMessage<br/>(fallback_used=True)"]
    FB -->|"All providers failed"| DEG["graceful_degrade_node<br/>(Log diagnostic & return safe reply)"]
    NODE -->|"Permanent 400/401"| ERR["error_handler_node<br/>(Fail fast, alert ops)"]
    OK --> END_NODE(["END"])
    DEG --> END_NODE
    ERR --> END_NODE
```

## 7. Important APIs, Classes, Methods, and Parameters

- `langgraph.types.RetryPolicy`:
  - `initial_interval: float = 0.5` — Delay before first retry (seconds).
  - `backoff_factor: float = 2.0` — Multiplier per retry.
  - `max_interval: float = 128.0` — Upper cap on wait duration.
  - `max_attempts: int = 3` — Total attempts (1 initial + retries).
  - `jitter: bool = True` — Randomizes delay to prevent thundering herds.
  - `retry_on: type[Exception] | tuple[type[Exception], ...] | Callable[[Exception], bool]` — Controls which exceptions retry.
- `Runnable.with_fallbacks(fallbacks: Sequence[Runnable], *, exceptions_to_handle=(Exception,))`
- `Runnable.with_retry(*, retry_if_exception_type=..., wait_exponential_jitter=True, stop_after_attempt=3)`

## 8. Syntax & Code Explanations

```python
from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy

class TransientRateLimitError(RuntimeError):
    """HTTP 429 / 503 transient failure."""

# Layer 1: Model-level fallback chain (primary -> backup)
resilient_model = primary_model.with_fallbacks(
    [backup_model],
    exceptions_to_handle=(TransientRateLimitError, TimeoutError),
)

# Layer 2: Node-level RetryPolicy targeting transient errors ONLY
policy = RetryPolicy(
    initial_interval=0.05,
    backoff_factor=2.0,
    max_attempts=3,
    jitter=False,
    retry_on=(TransientRateLimitError, TimeoutError),
)
builder.add_node("llm", call_llm_node, retry_policy=policy)
```

Notice how setting `retry_on` explicitly ensures permanent errors (`ValueError`, `401 AuthError`, `400 BadRequest`) **never** burn retry attempts!

## 9. Step-by-Step Implementation

1. Define (or import from SDKs) clear transient vs permanent exception types.
2. Always set explicit `timeout` and small `max_retries=0|1` on provider clients when orchestrating retries in LangGraph.
3. Build a fallback chain using `primary.with_fallbacks([secondary], exceptions_to_handle=TRANSIENT_ERRORS)`.
4. Attach `RetryPolicy(..., retry_on=TRANSIENT_ERRORS)` to pure/idempotent LLM nodes.
5. Wrap the node's final unrecoverable error boundary to return a clean, serializable `error` string and route to a degraded-mode response node (never swallow silently!).

## 10. Practical Examples

See [code/01_error_handling.py](./code/01_error_handling.py) for an offline-runnable LangGraph example featuring:

- Custom `TransientRateLimitError` (retryable) and `PermanentAuthError` (non-retryable).
- Node-level `RetryPolicy` proving a flaky call succeeds on attempt 2.
- `with_fallbacks()` routing transparently to a backup model when the primary exhausts retries.
- Permanent auth error skipping retries immediately (`attempts == 1`) and landing in a graceful degradation state.

## 11. Expected Output (Illustrative)

> *Note: `langgraph` is not preinstalled in this audit environment; illustrative output of running `python code/01_error_handling.py` with `langgraph>=1.0.0` and `langchain-core>=1.0.0`.*

```text
=== Error Handling Offline Demo ===
Case 1 (transient 1x) : recovered on attempt 2 (provider=primary)
Case 2 (primary down) : fell back cleanly (provider=backup, fallback_used=True)
Case 3 (auth error)   : failed fast in 1 attempt -> graceful degradation
All assertions passed!
```

## 12. Real-World Applications

- **High-Traffic APIs:** Surviving per-minute OpenAI/Gemini quota bursts with jittered backoff and cross-provider fallback.
- **Mission-Critical Support Bots:** Serving a polite, honest degraded-mode message + human handoff ticket when all LLM providers are unreachable.
- **Batch Document Pipelines:** Skipping one poisoned document safely without aborting a 10,000-document run.

## 13. Advantages & Limitations

### Advantages
- Native `RetryPolicy` integrates directly into LangGraph's execution engine and checkpoint replay.
- `with_fallbacks()` keeps failover logic declarative and easy to test.
- Explicit `retry_on` filters prevent wasteful retries on permanent errors.

### Limitations
- `RetryPolicy` re-executes the *entire node*—if the node also writes to a database or sends an email, retries can cause duplicate side effects! (Split side effects into separate nodes or make them idempotent.)
- Stacked retries (HTTP SDK × `with_retry` × `RetryPolicy` × `with_fallbacks`) can silently explode tail latency and spend if not coordinated.
- Fallback models can produce slightly different style or schema adherence than the primary model.

## 14. Common Mistakes & Troubleshooting

- **Multiplied Retries:** Leaving `ChatOpenAI(max_retries=3)` AND `RetryPolicy(max_attempts=3)` triggers up to 9 attempts before failing over!
- **Retrying Non-Idempotent Nodes:** Combining an LLM call and a Stripe charge/email send in one node with `RetryPolicy` risks double-charging on transient errors.
- **Swallowing Exceptions Silently:** Returning `{"answer": ""}` with no error field or log makes outages invisible.
- **Missing Timeouts:** Without `timeout=...`, a stalled upstream connection hangs the entire graph worker indefinitely.
- **Catching `BaseException`:** Never catch `KeyboardInterrupt` or `SystemExit` in fallback handlers.

## 15. Best Practices

1. Keep LLM nodes **pure/side-effect-free** so retrying them is always safe.
2. Always set explicit `timeout` values and coordinate retry counts across layers (avoid hidden multiplication).
3. Use jittered exponential backoff for transient errors only; fail fast on `400/401/403`.
4. Track `attempts`, `provider_used`, and `error_type` in state/logs for SLO dashboards.
5. Test failure paths regularly with fault-injecting mock models—never assume fallback code works until executed!

## 16. Comparison with Related Concepts

| Mechanism | Scope | Best Used For |
| :--- | :--- | :--- |
| **`RetryPolicy`** | Whole LangGraph node | Transient network / 429 / 503 blips on pure nodes |
| **`model.with_retry()`** | Single model Runnable | Fine-grained retry inside a node that does multiple steps |
| **`model.with_fallbacks()`** | Ordered list of Runnables | Switching to a backup model/provider when primary fails |
| **Conditional repair loop** | Multi-node graph cycle | Fixing semantic/schema errors using feedback prompts |

## 17. Key Takeaways

- Never rely on blind `except Exception:` blocks — classify transient vs permanent errors explicitly.
- Coordinate SDK retries, `RetryPolicy`, and `with_fallbacks()` so total worst-case attempts stay bounded.
- Always pair retries with **timeouts**, **jitter**, and **node idempotency**.
- Always test your retry and fallback paths offline with fault-injecting mocks.

## 18. Interview Questions & Answers

**Q1: Why is `RetryPolicy` dangerous on a node that mixes an LLM call with a database write or email send?**
> `RetryPolicy` re-executes the entire node function on failure. If the DB insert or email succeeded before a subsequent step failed, retrying the node executes that side effect twice. Split side effects into dedicated nodes or make them idempotent with unique idempotency keys.

**Q2: What happens if you leave `max_retries=3` on `ChatOpenAI` and also attach `RetryPolicy(max_attempts=3)`?**
> Retries multiply: each LangGraph attempt runs up to 3–4 SDK calls, leading to 12+ requests and massive tail latency before falling back to a secondary provider. Set SDK `max_retries=0` or `1` when managing retries explicitly in LangGraph.

**Q3: Which HTTP errors should you retry, and which should fail fast?**
> Retry transient errors like `429 Too Many Requests`, `500/502/503/504`, and socket timeouts (with exponential backoff and jitter). Fail fast on permanent errors like `400 Bad Request`, `401 Unauthorized`, `403 Forbidden`, and `404 Not Found`—retrying identical inputs won't fix them.

**Q4: What is the "thundering herd" problem and how does jitter prevent it?**
> When a provider briefly recovers from an outage, thousands of waiting clients retrying at identical fixed intervals (e.g., exactly 1s, 2s, 4s) slam it simultaneously and knock it down again. Jitter adds random spread to backoff delays, smoothing traffic recovery.

**Q5: How does a circuit breaker complement retries and fallbacks?**
> Retries and fallbacks still waste timeout latency hitting a dead primary on every single request. A circuit breaker tracks consecutive failures; once a threshold trips (`open`), traffic bypasses the primary immediately and routes straight to the fallback until a cooldown period allows a health probe (`half-open`).

## 19. Official Documentation & References

- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
