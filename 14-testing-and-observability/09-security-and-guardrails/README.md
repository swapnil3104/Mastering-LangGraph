# 09 — Security & Guardrails

> Part of [14 — Testing & Observability](../README.md).

## Overview

Autonomous agents widen the traditional attack surface: untrusted user inputs and retrieved documents can carry **prompt injections**, prompts and logs can leak **PII or API secrets**, and compromised model decisions can invoke **dangerous tools**. **Security and guardrails** apply defense-in-depth directly inside LangGraph topologies—screening inputs, redacting sensitive data, enforcing strict tool allowlists, bounding recursion, and sanitizing outputs.

## Learning Objectives

- Implement layered input and output guardrail nodes inside a `StateGraph` with early short-circuit routing.
- Detect and block common prompt-injection attempts before they reach model or tool nodes.
- Redact PII (emails, SSNs) and secret tokens (API keys) on both ingress and egress paths.
- Enforce least-privilege **tool allowlists** and argument validation before executing side-effectful tools.
- Pair deterministic guardrails with human-in-the-loop interrupts (`interrupt()`) and `recursion_limit` caps.

## Prerequisites

- Completion of [01 — Unit Testing](../01-unit-testing/README.md) through [08 — Performance Monitoring](../08-performance-monitoring/README.md).
- Basic familiarity with regex validation, least privilege, and OWASP LLM Top 10 risks.

## Concepts Covered

- Direct and indirect prompt-injection threat models
- Defense-in-depth: input rails, tool-policy gates, HITL approvals, output rails
- PII and secret detection/redaction patterns before LLM calls and traces
- Strict tool allowlists and parameter sandboxing
- Rate limiting, `recursion_limit`, and budget-based denial-of-service protection
- Red-teaming and regression-testing adversarial prompts offline

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Detailed 19-section guide covering prompt injection, PII redaction, allowlists, and red-teaming |
| [code/01_security_and_guardrails.py](./code/01_security_and_guardrails.py) | Runnable offline `StateGraph` with injection checks, PII scrubbing, and tool allowlist enforcement |
| [references.md](./references.md) | Official LangGraph/LangSmith docs and Current vs Deprecated API migration notes |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) to map agentic threats to concrete LangGraph architectural controls.
2. Run [code/01_security_and_guardrails.py](./code/01_security_and_guardrails.py) to verify blocking, redaction, and allowlist assertions.
3. Review [references.md](./references.md) for current `langgraph>=1.0.0` security and observability resources.

## Running the Example

```bash
python 14-testing-and-observability/09-security-and-guardrails/code/01_security_and_guardrails.py
```

Or run with `pytest`:

```bash
pytest 14-testing-and-observability/09-security-and-guardrails/code/01_security_and_guardrails.py
```

## Expected Outcomes

- You can build verifiable, defense-in-depth guardrail layers that reduce prompt-injection, data-leakage, and unauthorized-action risk across production LangGraph workflows.

## Official Documentation

- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test)
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
