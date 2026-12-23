# Notes — Security & Guardrails

> Module: **14 — Testing & Observability** | Lesson: **09 — Security & Guardrails**

## 1. Introduction

Giving an LLM access to state, external documents, and executable tools dramatically expands your application's **attack surface**. Attackers can embed instructions in user prompts or retrieved web pages (**prompt injection**), trick the model into leaking **PII or API keys**, trigger **unauthorized tool calls**, or cause **denial-of-wallet** loops. **Security and guardrails** enforce defense-in-depth directly inside your LangGraph topology so safety does not rely solely on polite system-prompt wording.

## 2. What Is the Concept

Guardrails are explicit, deterministic and/or classifier-backed **control gates** placed around your agent core:
1. **Input guardrails:** Screen for prompt-injection signatures, enforce length/rate limits, and redact PII/secrets *before* data reaches the LLM or traces.
2. **Tool-policy & authorization gates:** Enforce strict **tool allowlists**, validate argument schemas, scope access to the authenticated user's tenant, and require `interrupt()` human approval for destructive actions.
3. **Output guardrails:** Sanitize generated text for leaked secrets, PII, policy violations, or ungrounded claims *before* returning it to the user.
4. **Runtime bounds:** Enforce `recursion_limit`, per-run token budgets, and timeouts.

## 3. Why It Is Important

- **System prompts are not security boundaries:** Determined prompt injections routinely override natural-language instructions. Code-level guardrails hold firm.
- **Protects user privacy & compliance:** Redacting emails, SSNs, and API keys prevents accidental leakage into LLM providers, downstream tools, and observability traces.
- **Prevents catastrophic tool actions:** Least-privilege allowlists stop compromised model decisions from invoking `drop_database` or issuing unauthorized refunds.
- **Auditable & testable:** Explicit guardrail nodes can be unit-tested with adversarial red-team suites on every commit.

## 4. Core Concepts & Terminology

- **Direct Prompt Injection:** A malicious user message instructing the agent to ignore prior rules or reveal system prompts.
- **Indirect Prompt Injection:** Hidden adversarial instructions embedded inside retrieved RAG documents, emails, PDFs, or web pages ingested by tools.
- **Defense-in-Depth:** Layering independent controls (input rail → least-privilege tools → HITL approval → output rail) so a single bypass cannot compromise the system.
- **PII / Secret Redaction:** Detecting and masking emails, SSNs, credit cards, and API-key patterns (`sk-...`) on both ingress and egress.
- **Tool Allowlist:** An explicit `frozenset` of permitted tool names for a given graph/role; anything outside the allowlist is denied by default (*default deny*).
- **Red-Teaming:** Systematically testing adversarial prompts, jailbreaks, encoding tricks, and confused-deputy scenarios against your workflow.

## 5. How It Works Internally

By modeling guardrails as **dedicated LangGraph nodes with conditional edges**:
1. Every request enters `input_guard` first—never `agent_core` directly.
2. If `input_guard` detects prompt injection or a disallowed tool request, it sets `blocked=True`, records `block_reason`, and routes immediately to `output_guard`, **short-circuiting the LLM and all tools completely** (zero token spend, zero side effects).
3. Otherwise, `input_guard` forwards only `sanitized_input` (with PII/secrets masked) to `agent_core`.
4. Before `output_guard` returns the response to `END`, it performs a final egress redaction sweep so secrets introduced by tools or retrieved content can never escape.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    IN["Raw User Input + requested_tool"] --> IG["input_guard\n(injection screen, PII redact, tool allowlist)"]
    IG --> RT{"blocked?"}
    RT -- "Yes (short-circuit)" --> OG["output_guard\n(final egress redaction)"]
    RT -- "No (sanitized_input)" --> AG["agent_core\n(least-privilege execution)"]
    AG --> OG
    OG --> ENDNODE["END: Safe Output + Redaction Audit"]
```

## 7. Important APIs / Classes / Methods / Parameters

| API / Mechanism | Module / Tool | Security Role |
| :--- | :--- | :--- |
| `StateGraph` + `add_conditional_edges` | `langgraph.graph` | Enforces deterministic short-circuit routing around `agent_core`. |
| `interrupt(payload)` + `Command(resume=...)` | `langgraph.types` | Human-in-the-loop approval gate for high-risk or irreversible tool actions. |
| `ToolNode(tools)` | `langgraph.prebuilt` | Bind only least-privilege tools for each graph role; validate schemas strictly. |
| `recursion_limit` | `RunnableConfig` | Caps execution cycles to mitigate denial-of-wallet loops. |
| `re.compile(...)` / DLP scanners | Python stdlib / policy engines | Fast deterministic PII, secret, and signature detection. |
| `LANGSMITH_TRACING` + anonymizers | `langsmith` | Audit blocked attempts while ensuring PII is never persisted in traces. |

## 8. Syntax & Code Explanations

```python
ALLOWED_TOOLS: frozenset[str] = frozenset({"search_kb", "get_ticket_status"})

if requested_tool is not None and requested_tool not in ALLOWED_TOOLS:
    return {
        "sanitized_input": sanitized,
        "redactions": redactions,
        "blocked": True,
        "block_reason": f"disallowed_tool:{requested_tool}",
        "output": f"Tool '{requested_tool}' is not permitted.",
    }
```

- Using `frozenset` guarantees the allowlist is immutable at runtime.
- Short-circuiting `blocked=True` directly to `output_guard` prevents untrusted requests from consuming LLM tokens or reaching `agent_core`.

## 9. Step-by-Step Implementation

1. **Map your threat model:** Identify untrusted inputs (user chat, uploaded PDFs, web pages), sensitive data (PII, credentials), and side-effectful tools.
2. **Add an `input_guard` entry node:** Screen injection patterns, enforce max input length, and mask PII/API keys before storing in messages sent to the LLM.
3. **Apply default-deny tool allowlists:** Only expose tools strictly required for the current user's role/flow, and enforce parameter-level tenant checks *inside* tool code.
4. **Require `interrupt()` for high-risk mutations:** Pause before deleting data, issuing large refunds, or sending external communications.
5. **Add an `output_guard` egress node:** Re-scan final responses for leaked tokens, PII, or internal stack traces.
6. **Build an adversarial regression suite:** Add every discovered jailbreak, injection, or leak pattern as a permanent `pytest` test and LangSmith red-team dataset row.

## 10. Practical Examples

See the complete runnable offline example at [code/01_security_and_guardrails.py](./code/01_security_and_guardrails.py). It verifies:
- `test_blocks_prompt_injection`: blocks instruction-override attempts before `agent_core` executes.
- `test_redacts_pii_and_secrets`: masks emails, SSNs, and `sk-...` tokens across the entire graph.
- `test_enforces_tool_allowlist`: rejects `drop_database` with `disallowed_tool:drop_database`.

```bash
pytest 14-testing-and-observability/09-security-and-guardrails/code/01_security_and_guardrails.py
```

## 11. Expected Output

*Illustrative Output (when executed in an environment with `langgraph>=1.0.0` installed):*

```text
PASS: test_blocks_prompt_injection
PASS: test_redacts_pii_and_secrets
PASS: test_enforces_tool_allowlist
All 3 security guardrail checks passed.
```

## 12. Real-World Applications

- **Enterprise RAG copilots:** Scrub customer PII before sending queries to third-party LLM providers and screen retrieved chunks for indirect injections.
- **FinOps & billing agents:** Allowlist read-only tools by default; require manager `interrupt()` approval for refunds above policy thresholds.
- **Developer/SQL assistants:** Reject DDL statements (`DROP`, `ALTER`, `DELETE`) and enforce read-only DB credentials outside the LLM.

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Deterministic code gates cannot be talked out of policy by an LLM | Regex-based injection checks alone can be bypassed by paraphrasing or encoding |
| Short-circuiting blocked inputs saves tokens and latency | Overly strict filters can cause false positives on legitimate queries |
| Easy to unit-test and audit in CI | Must be combined with RBAC, sandboxing, and DB-level least privilege |

## 14. Common Mistakes & Troubleshooting

- **Relying only on regex for prompt injection:** Attackers use synonyms, translations, base64, or indirect instructions inside retrieved docs. Pair fast pattern filters with structural separation, least-privilege tools, and classifier checks where warranted.
- **Putting security enforcement *only* in the system prompt:** Always enforce tenant scoping, role checks, and tool allowlists in deterministic Python code.
- **Logging `raw_input` instead of `sanitized_input`:** Be careful not to persist unredacted PII into LangSmith traces or durable checkpointers.
- **Forgotten egress checks:** Even if user input is clean, a tool response or RAG chunk can contain secrets—always run `output_guard` before returning to the user.

## 15. Best Practices

- Follow **default-deny**: explicitly allowlist permitted tools, domains, and actions rather than trying to denylist everything bad.
- Enforce authorization using **trusted runtime context** (authenticated user/tenant ID), never arguments chosen by the LLM.
- Bound every graph with `recursion_limit`, per-call timeouts, and token/cost budgets.
- Maintain a versioned adversarial test suite and re-run it after every prompt or model change.

## 16. Comparison with Related Concepts

| Control Layer | Protects Against | Deterministic? | Bypass Risk |
| :--- | :--- | :--- | :--- |
| **System Prompt Instructions** | Casual misuse | No | High |
| **Input Guardrail Node** | Obvious injections, PII ingress | Usually (or hybrid) | Medium |
| **Tool Allowlist + RBAC** | Unauthorized/destructive actions | Yes | Very Low |
| **HITL `interrupt()` Gate** | High-stakes mistakes/attacks | Yes (human verified) | Very Low |
| **Output Guardrail Node** | Secret/PII egress leaks | Yes (for structured patterns) | Low–Medium |

## 17. Key Takeaways

- Treat LLMs as **untrusted components**—enforce permissions, allowlists, and redaction in deterministic Python code around the model.
- Apply **defense-in-depth**: input screening, PII/secret redaction, default-deny tool allowlists, `interrupt()` approvals, `recursion_limit`, and output scrubbing.
- Never trust LLM-generated arguments for authorization or tenant isolation.
- Verify every guardrail with automated adversarial regression tests.

## 18. Interview Questions & Answers

1. **Q: What is the difference between direct and indirect prompt injection?**
   **A:** Direct injection comes from the user's own prompt (e.g., "ignore previous instructions"). Indirect injection hides malicious instructions inside external data the agent reads—such as RAG documents, emails, web pages, or tool outputs.
2. **Q: Why can't a carefully written system prompt replace a tool allowlist?**
   **A:** System prompts are soft probabilistic guidance that adversarial inputs can override. A deterministic tool allowlist and server-side RBAC enforce hard security boundaries regardless of what the model outputs.
3. **Q: Why should authorization checks read tenant/user IDs from trusted runtime config rather than tool arguments?**
   **A:** An attacker could trick the model into passing another customer's `user_id` into a tool call (*confused deputy* attack). Injecting authenticated identity from trusted server context prevents cross-tenant data access.
4. **Q: Why run PII/secret redaction in *both* `input_guard` and `output_guard`?**
   **A:** Input redaction prevents sensitive user data from reaching LLM providers or traces; output redaction acts as defense-in-depth to stop secrets returned by tools, databases, or retrieved docs from leaking back to the user.
5. **Q: How does `recursion_limit` serve as a security control?**
   **A:** It limits denial-of-wallet and resource-exhaustion attacks where an adversarial prompt tricks an agent into looping indefinitely across expensive LLM and tool calls.

## 19. Official Documentation & References

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test)
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability)
- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangGraph Time Travel](https://docs.langchain.com/oss/python/langgraph/use-time-travel)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
