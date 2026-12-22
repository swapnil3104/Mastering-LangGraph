# 🔭 LangSmith Overview

> Master **LangSmith**, the **observability, tracing, dataset, evaluation, prompt-management, and monitoring platform** for LLM applications—essential for turning non-deterministic AI agents into trustworthy production software.

---

## 📑 Table of Contents

1. [🎯 What Is LangSmith & Why Observability Matters](#-1-what-is-langsmith--why-observability-matters)
2. [🔄 The AI Engineering Quality Flywheel](#-2-the-ai-engineering-quality-flywheel)
3. [🏗️ Core LangSmith Concepts & Hierarchy](#-3-core-langsmith-concepts--hierarchy)
4. [⚡ Enabling Tracing in 30 Seconds](#-4-enabling-tracing-in-30-seconds)
5. [📊 Evaluations: Datasets, Evaluators & Experiments](#-5-evaluations-datasets-evaluators--experiments)
6. [💻 Practical Code Examples](#-6-practical-code-examples)
7. [📐 Quality, Cost & Latency Evaluation Metrics](#-7-quality-cost--latency-evaluation-metrics)
8. [🌍 Real-World Debugging & Monitoring Workflows](#-8-real-world-debugging--monitoring-workflows)
9. [✅ Advantages & Limitations](#-9-advantages--limitations)
10. [🚀 Advanced Capabilities: Prompt Hub, Feedback & Online Evals](#-10-advanced-capabilities-prompt-hub-feedback--online-evals)
11. [⚠️ Common Mistakes & Best Practices](#-11-common-mistakes--best-practices)
12. [🎤 Interview Points](#-12-interview-points)
13. [⚡ Quick Revision](#-13-quick-revision)
14. [📖 Official Documentation & References](#-14-official-documentation--references)

---

## 🎯 1. What Is LangSmith & Why Observability Matters

Traditional software fails loudly with stack traces. **LLM agents fail silently**—they return `HTTP 200 OK` with confident hallucinations, bloated token bills, wrong tool calls, or subtle regressions after a tiny prompt tweak.

**LangSmith** is LangChain's **framework-agnostic observability, evaluation, and monitoring platform** that works with:
- **LangGraph** (zero-config automatic node/edge/state tracing!)
- **LangChain** (zero-config Runnable tracing!)
- **Raw OpenAI / Anthropic / Gemini SDKs & plain Python** (via `@traceable` or wrappers!)

---

## 🔄 2. The AI Engineering Quality Flywheel

```mermaid
flowchart LR
    DEV["1. Build Graph<br/>(LangGraph)"] --> TR["2. Trace Every Run<br/>(Inputs, Tools, Latency, Tokens)"]
    TR --> DS["3. Curate Edge Cases<br/>(Production Traces -> Dataset)"]
    DS --> EV["4. Run Experiments<br/>(Compare Prompts / Models)"]
    EV --> MON["5. Deploy & Monitor<br/>(Online Evals + Alerts)"]
    MON --> TR
```

---

## 🏗️ 3. Core LangSmith Concepts & Hierarchy

| Concept | Definition | Analogy |
| :--- | :--- | :--- |
| **Project** | Container grouping traces for an app/environment (`dev`, `prod`) | Log workspace |
| **Trace** | Complete end-to-end execution tree of a single request | Flight recording |
| **Run (Span)** | Single step inside a trace (one node, LLM call, tool call, or retriever) | Function frame |
| **Thread** | Groups multi-turn traces sharing the same `thread_id` | Full conversation |
| **Dataset** | Curated collection of `(inputs, expected_outputs)` examples | Unit-test fixture |
| **Evaluator** | Automated function / LLM-as-judge scoring an output | Test assertion |
| **Experiment** | Evaluation run comparing a graph version against a Dataset | CI test report |
| **Feedback** | Thumbs up/down, user corrections, or automated scores attached to a run | Quality signal |

---

## ⚡ 4. Enabling Tracing in 30 Seconds

Set three environment variables in `.env`—**no graph code changes needed**!

```ini
LANGSMITH_TRACING=true
LANGSMITH_API_KEY="lsv2_your_api_key_here"
LANGSMITH_PROJECT="langgraph-foundations"
```

*(Note: Legacy `LANGCHAIN_TRACING_V2=true` and `LANGCHAIN_API_KEY` remain supported for backward compatibility, though `LANGSMITH_*` is the modern convention.)*

### Optional: Tracing Pure Python Functions with `@traceable`

```python
from langsmith import traceable

@traceable(name="retrieve_policy", run_type="retriever")
def retrieve_policy(topic: str) -> list[str]:
    return [f"Policy doc for {topic}: refunds allowed within 30 days."]
```

---

## 📊 5. Evaluations: Datasets, Evaluators & Experiments

| Evaluation Type | How It Works | Speed & Cost | Best For |
| :--- | :--- | :---: | :--- |
| **Deterministic Code** | Exact match, JSON schema check, regex, tool-name assertion | ⚡ Instant / Free | Routing accuracy, formatting, guardrails |
| **LLM-as-a-Judge** | Grader LLM scores faithfulness, tone, correctness (0–1) | Moderate / Paid | Open-ended answers, groundedness |
| **Human Annotation** | Subject-matter experts grade inside Annotation Queues | Slow / High value | Gold-standard datasets, edge cases |

---

## 💻 6. Practical Code Examples

### 6.1 Adding Custom Metadata & Tags to a LangGraph Trace

```python
config = {
    "configurable": {"thread_id": "user-42-session-9"},
    "tags": ["production", "support-agent", "v1.2"],
    "metadata": {
        "user_tier": "enterprise",
        "model_variant": "gpt-4o-mini",
    },
    "run_name": "support_triage_turn",
}

# result = graph.invoke({"messages": [...]}, config=config)
```

### 6.2 Running a Programmatic Evaluation Experiment

```python
from langsmith import Client

client = Client()

# 1. Create or fetch a dataset
dataset_name = "langgraph-routing-eval"
if not client.has_dataset(dataset_name=dataset_name):
    ds = client.create_dataset(dataset_name=dataset_name)
    client.create_examples(
        inputs=[
            {"ticket": "Double charge on my invoice"},
            {"ticket": "App crashes on login"},
        ],
        outputs=[
            {"category": "billing"},
            {"category": "technical"},
        ],
        dataset_id=ds.id,
    )

# 2. Target function wrapping your graph/router
def target_fn(inputs: dict) -> dict:
    text = inputs["ticket"].lower()
    cat = "billing" if "invoice" in text or "charge" in text else "technical"
    return {"category": cat}

# 3. Deterministic evaluator
def exact_category_match(inputs: dict, outputs: dict, reference_outputs: dict) -> dict:
    passed = outputs["category"] == reference_outputs["category"]
    return {"key": "category_accuracy", "score": int(passed)}

# 4. Execute experiment
# results = client.evaluate(
#     target_fn,
#     data=dataset_name,
#     evaluators=[exact_category_match],
#     experiment_prefix="router-v1",
# )
```

---

## 📐 7. Quality, Cost & Latency Evaluation Metrics

# Dataset Accuracy Score

$$
\text{Acc} = \frac{1}{N} \sum_{i=1}^{N} \mathbb{I}\!\big[\hat{y}_i = y_i\big]
$$

# Total Request LLM Cost Formula

$$
C_{\text{run}} = \frac{T_{\text{in}}}{10^{6}} \cdot P_{\text{in}} + \frac{T_{\text{out}}}{10^{6}} \cdot P_{\text{out}}
$$

Where $T_{\text{in}}, T_{\text{out}}$ are input/output tokens tracked automatically inside LangSmith runs, and $P_{\text{in}}, P_{\text{out}}$ are prices per million tokens.

# Percentile Latency Tracking

Production monitoring tracks **P50** (median) and **P95/P99** (tail latency), not just averages, because a few slow tool retries dramatically hurt user experience!

---

## 🌍 8. Real-World Debugging & Monitoring Workflows

| Scenario | How LangSmith Solves It |
| :--- | :--- |
| *"Why did the agent take 18 seconds?"* | Waterfall flamegraph pinpoints the exact slow node or LLM call |
| *"Token bill doubled overnight!"* | Cost dashboard highlights runaway retry loops or oversized context |
| *"Did switching Gemini ↔ GPT hurt quality?"* | Side-by-side Experiment comparison over the same Dataset |
| *"A customer reported a weird hallucination."* | Search by `thread_id` / metadata → inspect state → **Add to Dataset** |

---

## ✅ 9. Advantages & Limitations

| ✅ Advantages | ❌ Limitations |
| :--- | :--- |
| Zero-config deep integration with LangGraph & LangChain | Managed SaaS has usage-based pricing at high trace volume |
| Framework-agnostic (`@traceable` works with any Python code) | Sending sensitive PII requires redaction/masking or self-hosting |
| Unifies tracing, datasets, evals, prompts, and monitoring | Can feel overwhelming if teams don't start with simple core metrics |
| Makes prompt/model regressions measurably visible | — |

---

## 🚀 10. Advanced Capabilities: Prompt Hub, Feedback & Online Evals

- **Prompt Versioning / Hub:** Manage, version, and roll back prompts without redeploying backend code.
- **Online Evaluators:** Automatically sample and score live production traffic for hallucination, toxicity, or policy violations.
- **Alerts & Automations:** Trigger webhooks/Slack alerts when error rate or P95 latency spikes.
- **Self-Hosting (Enterprise):** Deploy inside your own VPC for strict data residency and compliance.

---

## ⚠️ 11. Common Mistakes & Best Practices

| ❌ Common Mistake | ✅ Best Practice |
| :--- | :--- |
| Leaving `LANGSMITH_TRACING=true` with no separate `dev`/`prod` projects | Separate `LANGSMITH_PROJECT` per environment (`my-app-dev`, `my-app-prod`) |
| Relying purely on "vibe checks" before shipping prompt edits | Convert real failure traces into a regression Dataset |
| Tracing raw sensitive PII/secrets unmasked | Enable secret/PII anonymizers or redact inputs in node wrappers |
| Using only LLM-as-judge for things code can check | Prefer fast deterministic evaluators first (JSON validity, routing, tools) |

---

## 🎤 12. Interview Points

- **Q1: Why isn't traditional APM (like Datadog logs) enough for LLM agents?**  
  *APM shows HTTP status codes and stack traces, but agents fail semantically with `200 OK`. You need nested prompt/tool/token traces, state diffs, and dataset-based evals.*
- **Q2: Explain the difference between a Trace and a Run in LangSmith.**  
  *A **Trace** represents the full end-to-end execution tree of one invocation; a **Run** (span) is an individual node, model call, or tool execution inside that trace.*
- **Q3: Can you use LangSmith without LangChain or LangGraph?**  
  *Yes—via `@traceable` or OpenAI/Anthropic client wrappers.*

---

## ⚡ 13. Quick Revision

- **Core identity:** Observability + Evaluation + Monitoring platform (framework-agnostic).
- **3 env vars:** `LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`.
- **Hierarchy:** `Project` → `Thread` → `Trace` → `Run` (span).
- **Quality loop:** Trace → Curate Dataset → Evaluate Experiment → Monitor Prod.

---

## 📖 14. Official Documentation & References

| Resource | URL |
| :--- | :--- |
| **LangSmith Docs Home** | https://docs.langchain.com/langsmith/home |
| **Observability Quickstart** | https://docs.langchain.com/langsmith/observability-quickstart |
| **Evaluation Guide** | https://docs.langchain.com/langsmith/evaluation |
| **LangSmith Platform** | https://smith.langchain.com |
| **Previous Note** | [langgraph-overview.md](./langgraph-overview.md) |
| **Next Recommended Note** | [ecosystem-comparison.md](./ecosystem-comparison.md) |
