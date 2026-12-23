# Notes — Tool Error Handling

> Module: **06 — Tools & Tool Calling** | Lesson: **07 — Tool Error Handling**

## 1. Introduction

Demo agents assume every API answers in 100ms with clean JSON and every LLM sends flawless arguments. Production systems face a harsher reality: rate limits (HTTP 429), network timeouts, malformed dates (`"next Tuesday"` instead of `"2026-12-22"`), unknown SKUs, and transient 503 outages.

Well-engineered **tool error handling** turns most tool failures from hard crashes into **structured, actionable observations**—letting the agent retry, fix its arguments, pick another tool, or explain the issue gracefully to the user.

---

## 2. What Is the Concept?

Tool error handling is a layered strategy inside LangGraph covering:
1. **Input validation recovery:** Returning clear instructions when Pydantic or domain validation fails.
2. **Transient failure retry:** Automatically retrying idempotent read operations on temporary glitches (`TimeoutError`, 429, 503).
3. **Controlled error conversion (`handle_tool_errors`):** Catching expected exceptions inside `ToolNode` and converting them into `ToolMessage(status="error")` so the graph keeps running.
4. **Fail-fast for fatal errors:** Allowing programmer bugs or fatal config errors (e.g., invalid `OPENAI_API_KEY`, `MemoryError`) to bubble up immediately to alerting/monitoring.

---

## 3. Why It Is Important

- **Enables LLM self-correction:** When a tool says `"Date must be ISO YYYY-MM-DD, received '12/22/26'"`, the model immediately fixes the format on the next turn.
- **Protects uptime:** A single flaky third-party API does not abort the entire user session.
- **Prevents secret leaks:** Sanitized error handlers ensure database connection strings, API keys, and internal stack traces never enter LLM prompts or end-user chat replies.
- **Controls cost:** Bounded retries prevent infinite retry storms on permanently broken endpoints.

---

## 4. Core Concepts & Terminology

| Term | Meaning |
| :--- | :--- |
| **`handle_tool_errors`** | Parameter on `ToolNode` controlling whether/how exceptions convert into error `ToolMessage`s. |
| **`_default_handle_tool_errors`** | LangGraph's default handler converting model/validation errors safely while managing exception surfacing. |
| **`ToolMessage(status="error")`** | Standard error observation returned to the LLM with matching `tool_call_id`. |
| **`ToolException`** | Optional exception class (`langchain_core.tools.ToolException`) signaling a known tool-level failure. |
| **Recoverable error** | Bad argument format, unknown ID, or transient network blip that the model or retry loop can handle. |
| **Fatal error** | Unrecoverable bug, corrupted credentials, or security breach that should stop the run and page engineers. |
| **Self-correction loop** | `model (bad call) → ToolNode (error ToolMessage) → model (fixed call) → ToolNode (success)`. |

---

## 5. How It Works Internally

When a tool raises an exception inside `ToolNode`:
1. `ToolNode` checks `handle_tool_errors`:
   - `False`: re-raises immediately, crashing/aborting the graph run.
   - `True`: catches generic `Exception` and builds a `ToolMessage(status="error")` with a standard message instructing the model to fix mistakes.
   - `str`: catches generic `Exception` and uses your fixed string as `ToolMessage.content`.
   - `type[Exception]` or `tuple[type[Exception], ...]`: catches **only** matching exception classes (letting others bubble up!).
   - `Callable`: invokes your custom formatter `fn(exc) -> str` (inspecting its parameter type annotation to catch matching exception classes selectively!).
2. `ToolNode` returns that error `ToolMessage` matching the originating `tool_call_id`.
3. Edge `"tools" -> "model"` feeds the error observation back to the LLM.
4. The LLM reads the error and either retries with corrected parameters, tries a fallback tool, or explains the problem to the user.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    CALL["Tool Invocation\ninside ToolNode"] --> WRAP["wrap_tool_call\n(Bounded Retry on Transient Errors)"]
    WRAP --> EXEC{"Execution Succeeded?"}
    EXEC -- "Yes" --> OK["ToolMessage(status='success')"]
    EXEC -- "No (Exception)" --> CLASS{"Matches\nhandle_tool_errors?"}
    CLASS -- "No (Fatal)" --> RAISE["Propagate Exception\n(Alert / Fail Fast)"]
    CLASS -- "Yes (Recoverable)" --> SAN["Sanitize Message\n(Strip secrets / stack traces)"]
    SAN --> ERR["ToolMessage(status='error',\nactionable fix hint)"]
    ERR --> LLM["Model Node\n(Self-correct / fallback / explain)"]
    OK --> LLM
```

---

## 7. Important APIs, Classes, Methods & Parameters

### All 5 `handle_tool_errors` Modes on `ToolNode`

| Mode | Example | Behavior |
| :--- | :--- | :--- |
| **`bool`** | `handle_tool_errors=True` / `False` | `True` catches exceptions into default error `ToolMessage`; `False` raises immediately. |
| **`str`** | `handle_tool_errors="Service temporarily unavailable."` | Always returns that sanitized static message on error. |
| **`type` / `tuple`** | `handle_tool_errors=(ValueError, TimeoutError)` | Catches only listed types; all other exceptions propagate. |
| **`Callable`** | `handle_tool_errors=format_err` | Calls your function returning a custom `str`; if the argument is type-annotated (e.g., `def f(e: ValueError) -> str`), catches only matching types! |
| **Default** | Omitted (`_default_handle_tool_errors`) | Handles standard tool invocation/validation errors safely out of the box. |

---

## 8. Syntax & Code Explanations

```python
from langchain_core.tools import tool
from langgraph.prebuilt import ToolNode

def friendly_error_handler(error: ValueError) -> str:
    """Only catch ValueError; let unexpected bugs bubble up."""
    return (
        f"Invalid input: {error}. "
        "Please fix the arguments and retry using ISO date format YYYY-MM-DD."
    )

tool_node = ToolNode(
    tools=[lookup_booking],
    handle_tool_errors=friendly_error_handler,
)
```

Why this pattern is ideal in production:
- **Type-annotated `error: ValueError`** means a `RuntimeError` or `KeyError` bug in your code is *never* swallowed silently!
- The returned string gives the LLM **exact instructions** to self-correct (`YYYY-MM-DD`), dramatically improving retry success rates.

---

## 9. Step-by-Step Implementation

1. Classify each failure mode in your tool as **transient** (retryable automatically), **recoverable** (return actionable error to LLM), or **fatal** (propagate).
2. Add bounded retry logic (e.g., max 2–3 attempts) for **idempotent** tools on transient errors (`TimeoutError`, HTTP 429/503) inside `wrap_tool_call` or the tool client.
3. Configure `ToolNode(tools, handle_tool_errors=custom_handler)` to sanitize recoverable errors and attach clear fix instructions.
4. Keep `handle_tool_errors` narrow (`ValueError`, `ToolException`, domain errors) rather than blindly catching `BaseException` or leaking raw `traceback` strings.
5. Guard the overall loop with `recursion_limit` so persistent tool errors cannot trap the LLM in endless retries.

---

## 10. Practical Examples

See [code/01_tool_error_handling.py](./code/01_tool_error_handling.py). It demonstrates:
- A complete **LLM self-correction loop**: Turn 1 passes bad date `"12/22/2026"` → `ValueError` → sanitized error `ToolMessage` → Turn 2 fixes date to `"2026-12-22"` → succeeds!
- Selective `handle_tool_errors` catching `ValueError` while allowing a fatal `RuntimeError` to propagate cleanly when testing fail-fast behavior.
- `handle_tool_errors="static fallback"` mode returning a safe sanitized message.
- A bounded retry `wrap_tool_call` wrapper automatically recovering from a flaky tool that fails once with `TimeoutError` and succeeds on attempt 2.

---

## 11. Expected Output

> **Illustrative Output:** `langgraph` and `langchain` are not preinstalled in this audit environment. Running `python 06-tools-and-tool-calling/07-tool-error-handling/code/01_tool_error_handling.py` with `langgraph>=1.0.0` and `langchain>=1.0.0` produces:

```text
=== 1. LLM Self-Correction Loop ===
[Turn 1] ToolMessage(status='error'): Invalid input: Expected YYYY-MM-DD, got '12/22/2026'. Please retry with ISO format YYYY-MM-DD.
[Turn 2] ToolMessage(status='success'): Flights on 2026-12-22: 3 available (from $420).
Final AIMessage: Found flights: Flights on 2026-12-22: 3 available (from $420).

=== 2. Selective Fail-Fast (Fatal Exception Propagates) ===
Caught expected fatal RuntimeError: Database credential missing

=== 3. Static String Fallback Mode ===
ToolMessage(status='error'): Service temporarily unavailable. Please try again later.

=== 4. Bounded Retry Wrapper (Transient TimeoutError) ===
Total attempts for flaky_quote: 2
ToolMessage(status='success'): Quote succeeded on attempt 2: $99.00
All assertions passed!
```

---

## 12. Real-World Applications

- **SQL / Code execution agents:** Return syntax errors cleanly so the model rewrites the query and re-runs.
- **Booking & scheduling assistants:** Convert invalid dates or unavailable slots into structured alternatives.
- **Payment & banking integrations:** Fail fast on credential/integrity errors while retrying idempotent read checks.
- **Multi-provider search:** Fall back to a secondary search provider when the primary hits rate limits.

---

## 13. Advantages & Limitations

### Advantages
- Higher end-to-end task completion rate via automatic self-correction.
- Better observability when fatal bugs fail loudly instead of being masked.
- Safer UX with zero leaked tracebacks or secrets.

### Limitations
- **Retry loops add latency & cost:** Every self-correction turn consumes an extra LLM inference call.
- **Non-idempotent writes must not auto-retry blindly:** Retrying `charge_card()` after a read timeout can double-charge unless protected by an idempotency key!
- **Over-broad `handle_tool_errors=True` can hide bugs:** Real code crashes become quiet strings in chat logs unless you log/monitor them separately.

---

## 14. Common Mistakes & Troubleshooting

1. **Catching `Exception` and returning `f"{traceback.format_exc()}"`:** Huge token waste, leaks file paths/secrets, and confuses the LLM.
2. **Auto-retrying non-idempotent POST requests without idempotency keys:** Risks duplicate orders, emails, or payments.
3. **Vague error messages like `"Error occurred"`:** Gives the model zero clue how to fix its arguments, causing repeated identical bad calls.
4. **Swallowing fatal errors silently:** If a tool fails because an env var is missing, returning a vague message to the LLM hides an outage from ops teams. Log structured errors AND let fatal exceptions propagate (or alert).
5. **Forgetting a retry cap:** Always cap both wrapper-level retries (e.g., max 2–3) and graph-level `recursion_limit`.

---

## 15. Best Practices

- Log the **full exception** (with stack trace and `tool_call_id`) to your observability sink, while sending only a **short, sanitized, actionable message** to the LLM.
- Write error messages in the shape: **what failed + why + how to fix it**.
- Only auto-retry **idempotent** operations on transient errors (`TimeoutError`, HTTP 429, 502, 503, 504).
- Prefer **typed callable error handlers** or **exception tuples** over blanket `handle_tool_errors=True` in critical services.
- Pair error handling with circuit breakers or human escalation after N consecutive failures.

---

## 16. Comparison with Related Concepts

| Mechanism | Handled By | Extra LLM Call? | Best For |
| :--- | :--- | :--- | :--- |
| **Bounded retry in `wrap_tool_call`** | Deterministic Python code | No | Transient network timeouts, HTTP 429/503 |
| **`handle_tool_errors` callable** | `ToolNode` → LLM | Yes (self-correction turn) | Invalid arguments, business rule rejections, missing records |
| **`handle_tool_errors=False` / selective miss** | Propagates to caller / monitor | No | Fatal config bugs, auth failures, programming errors |
| **Fallback node in `StateGraph`** | Graph conditional edge | Optional | Escalation to human support or degraded response |

---

## 17. Key Takeaways

- Never return raw stack traces or secrets in `ToolMessage`s.
- Combine **deterministic bounded retries** (transient I/O) with **actionable `ToolMessage(status="error")`** (LLM self-correction).
- Use selective exception catching so fatal bugs fail fast and loud.
- Always guard idempotency before retrying mutating tools.

---

## 18. Interview Questions & Answers

**Q1: Why is `handle_tool_errors=True` risky in production if used without logging?**
> **A:** Blanket catching converts real bugs (`KeyError`, `TypeError`, missing API keys) into polite `ToolMessage` strings. Users get confusing answers, the LLM wastes turns trying to "fix" a backend bug, and alerting systems never see an exception unless you explicitly log errors inside a wrapper or handler.

**Q2: What makes an error message effective for LLM self-correction?**
> **A:** Actionability and specificity: state *what* failed, *why* it failed (sanitized), and the *exact valid format or alternative* to try next (e.g., `"Expected ISO date YYYY-MM-DD, got '12/22/2026'"`).

**Q3: How do you catch only `ValueError` in `ToolNode` while letting `RuntimeError` crash the run?**
> **A:** Either pass `handle_tool_errors=ValueError` (or a tuple `(ValueError, TimeoutError)`), or pass a callable whose parameter is type-annotated as `def handler(e: ValueError) -> str:`.

**Q4: Why should transient retries happen inside `wrap_tool_call` instead of letting the LLM retry?**
> **A:** Retrying a `TimeoutError` in Python avoids an expensive, slow LLM round-trip and guarantees deterministic exponential backoff. Reserve LLM round-trips for errors that actually require reasoning or changing arguments.

**Q5: What danger arises when automatically retrying a tool like `charge_customer_card`?**
> **A:** If the server processed the charge and the response timed out in transit, an automatic retry can double-charge the customer. Always require an idempotency key for retryable mutations—or disable automatic retries for non-idempotent side effects.

---

## 19. Official Documentation & References

- [LangGraph Graph API Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain Tools Guide](https://docs.langchain.com/oss/python/langchain/tools)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Agents Guide](https://docs.langchain.com/oss/python/langchain/agents)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
