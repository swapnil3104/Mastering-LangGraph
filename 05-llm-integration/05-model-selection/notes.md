# Notes — Model Selection

> Module: **05 — LLM Integration** | Lesson: **05 — Model Selection**

## 1. Introduction

In early prototypes, developers drop a single flagship model into every node of their graph. In production, 70–85% of steps—intent routing, query rewriting, summarization, JSON extraction, safety checks—do not require frontier reasoning. Choosing the right model per node and routing dynamically by task complexity routinely cuts API costs by 5x–20x while dramatically improving latency.

## 2. What Is the Concept

**Model Selection** is the practice of assigning and switching chat models intentionally across a LangGraph workflow based on task requirements, budget, latency targets, and privacy rules:

- **Per-Node Specialization:** Fast mini models for classification/formatting; stronger models for synthesis, planning, or code generation.
- **Dynamic Tier Routing:** Inspecting query complexity or confidence to route requests to `"fast"`, `"balanced"`, or `"reasoning"` models.
- **Runtime Configuration:** Using `init_chat_model(..., configurable_fields=...)` and `RunnableConfig["configurable"]` to swap models per tenant, request, or A/B experiment without recompiling the graph.

## 3. Why It Is Important

- **Unit Economics:** Frontier reasoning models can cost 10x–30x more per token than small models.
- **Latency & UX:** Small models respond 3x–8x faster, making interactive graphs feel snappy.
- **Data Privacy & Compliance:** Regulated or PII-heavy tasks may require routing strictly to local/on-prem models (e.g., Ollama) or approved cloud regions.
- **Avoiding Over-Engineering & Under-Powering:** Complex multi-hop planning fails on tiny models (causing expensive retries!), while simple yes/no routing wastes money on flagship models.

## 4. Core Concepts & Terminology

| Tier | Typical Role in LangGraph | Relative Cost | Relative Speed |
| :--- | :--- | :--- | :--- |
| **Fast / Mini** | Classification, routing, entity extraction, short rewrites | `$` (Lowest) | Fastest |
| **Balanced / Standard** | General Q&A, RAG synthesis, tool calling, multi-turn chat | `$$` | Fast |
| **Reasoning / Frontier** | Complex planning, math/code debugging, ambiguous judgment | `$$$`–`$$$$` | Slower |
| **Local / Self-Hosted** | Offline dev, zero-egress PII processing, predictable fixed cost | Infra only | Hardware-dependent |

## 5. How It Works Internally

1. **Registry Lookup:** Your graph maps logical tier names (`"fast"`, `"balanced"`, `"reasoning"`) to pre-configured `BaseChatModel` instances (or a `configurable_fields` factory).
2. **Router Decision:** Either a deterministic heuristic (token length, keywords, tenant plan), a fast classifier node, or `config["configurable"]["tier"]` selects the tier.
3. **Allowlist Guard:** Validate any runtime override against an explicit allowlist before calling `init_chat_model()` so callers cannot trigger unauthorized or ultra-expensive models.
4. **Telemetry Tracking:** Record `model_tier`, `model_name`, `input_tokens`, `output_tokens`, and estimated USD cost in state to monitor savings continuously.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    START(["START"]) --> ASSESS["assess_complexity_node<br/>(Heuristics / fast classifier / config override)"]
    ASSESS --> ROUTE{"selected_tier"}
    ROUTE -- "fast" --> FAST["fast_model_node<br/>(Low latency, low cost)"]
    ROUTE -- "balanced" --> BAL["balanced_model_node<br/>(General RAG / tool use)"]
    ROUTE -- "reasoning" --> REASON["reasoning_model_node<br/>(Deep analysis / hard tasks)"]
    FAST --> CONF{"Low confidence?"}
    CONF -- "Yes (escalate)" --> REASON
    CONF -- "No" --> COST["record_cost_node"]
    BAL --> COST
    REASON --> COST
    COST --> END_NODE(["END"])
```

## 7. Important APIs, Classes, Methods, and Parameters

- `init_chat_model(model=None, configurable_fields=("model", "model_provider", "temperature"), config_prefix="llm")`
  - Leaving `model=None` or setting a default lets you pass `config={"configurable": {"llm_model": "gpt-4o-mini", "llm_model_provider": "openai"}}` at runtime.
  - Note: `configurable_fields` accepts `"any"` or an explicit tuple of safe field names (prefer an explicit tuple!).
- `RunnableConfig` — Carries `configurable: dict[str, Any]` per invocation without mutating shared graph state.

## 8. Syntax & Code Explanations

```python
from langchain.chat_models import init_chat_model
from langchain_core.runnables import RunnableConfig

# Runtime-configurable model (requires provider API keys when called live)
configurable_model = init_chat_model(
    "openai:gpt-4o-mini",
    temperature=0.0,
    configurable_fields=("model", "model_provider", "temperature"),
    config_prefix="chat",
)

# Override per invocation without rebuilding the graph:
# reply = configurable_model.invoke(
#     messages,
#     config={
#         "configurable": {
#             "chat_model": "gemini-2.5-flash",
#             "chat_model_provider": "google_genai",
#             "chat_temperature": 0.2,
#         }
#     },
# )
```

Always validate user-supplied `configurable` values against an allowlist (`ALLOWED_TIERS`) in web APIs!

## 9. Step-by-Step Implementation

1. Define a `ModelSpec` dataclass holding `name`, `tier`, `input_cost_per_1m`, `output_cost_per_1m`, and `supports_structured_output`.
2. Build a `MODEL_REGISTRY` dictionary mapping logical tiers (`"fast"`, `"balanced"`, `"reasoning"`) to `BaseChatModel` instances and specs.
3. Add a `select_model_node` that checks (a) allowlisted `RunnableConfig["configurable"]` override, (b) complexity/privacy rules, and (c) writes `selected_tier` into state.
4. Execute the selected model, optionally escalating from `"fast"` to `"reasoning"` if confidence falls below a threshold.
5. Record estimated cost per invocation and compare against an all-frontier baseline during evaluation.

## 10. Practical Examples

See [code/01_model_selection.py](./code/01_model_selection.py) for a complete offline-runnable example featuring:

- Logical model tiers (`"fast"`, `"balanced"`, `"reasoning"`) with pricing metadata.
- Complexity-based routing plus explicit `RunnableConfig["configurable"]["model_tier"]` overrides (with allowlist enforcement).
- Automatic confidence-based escalation from `"fast"` → `"reasoning"`.
- Side-by-side cost comparison showing savings vs calling the reasoning model for every request.

## 11. Expected Output (Illustrative)

> *Note: `langgraph` is not preinstalled in this audit environment; illustrative output of running `python code/01_model_selection.py` with `langgraph>=1.0.0` and `langchain-core>=1.0.0`.*

```text
=== Model Selection Offline Demo ===
Simple query   : tier=fast, escalated=False, cost=$0.000018
Standard query : tier=balanced, escalated=False, cost=$0.000062
Hard query     : tier=reasoning, escalated=False, cost=$0.000450
Ambiguous q    : tier=fast -> escalated -> reasoning, cost=$0.000468
Config override: tier=balanced (forced via RunnableConfig)
Invalid override blocked safely: ValueError
Total tiered cost vs all-reasoning baseline: saved >50%!
All assertions passed!
```

## 12. Real-World Applications

- **Multi-Tenant SaaS Copilots:** Free-tier users route to fast/mini models; enterprise tiers unlock frontier or dedicated regional models via `RunnableConfig`.
- **Privacy-First Triage:** Regex/classifier detects PII/HIPAA tags and forces routing to a local Ollama model with zero external egress.
- **Coding & Research Agents:** Use a fast model for file search/summarization loops and a reasoning model only for architecture planning and final patches.

## 13. Advantages & Limitations

### Advantages
- Significant cost and latency reduction without harming accuracy on difficult queries.
- Clean A/B testing via `RunnableConfig` overrides without redeploying graphs.
- Explicit capability checks prevent assigning tool-calling nodes to weak models that don't support them.

### Limitations
- Misrouting hard queries to a cheap model adds latency and cost when escalation triggers repeatedly (cascade tax).
- Prompts tuned carefully for one provider/model sometimes behave slightly differently on another—always run regression evals before switching!
- Provider outages require combining model selection with fallback chains (covered in [08 — Error Handling](../08-error-handling/README.md)).

## 14. Common Mistakes & Troubleshooting

- **Trusting Unvalidated `configurable` Strings:** Allowing API callers to pass arbitrary model names risks billing spikes or crashy typos.
- **Using Cheap Models Everywhere Without Evals:** Silent quality drops + retries can cost *more* than a balanced model.
- **Forgetting Prompt Caching Effects:** Switching providers mid-conversation discards prefix caches, sometimes negating token-price savings.
- **Hardcoding Model Version Strings in 10 Files:** Always centralize model names in a registry/config module so upgrades take one edit.

## 15. Best Practices

1. Start with a strong baseline to establish accuracy metrics on an eval set, *then* downgrade individual nodes to cheaper models while verifying eval scores hold.
2. Centralize model strings, pricing, and capability flags in a single registry module.
3. Always allowlist `configurable_fields` overrides in production services.
4. Track **cost per successfully resolved task**, not just price per million tokens!
5. Pin explicit model snapshots in regulated production apps to avoid surprise behavior shifts.

## 16. Comparison with Related Concepts

| Pattern | When Decided | Overhead | Best For |
| :--- | :--- | :--- | :--- |
| Static per-node assignment | Graph build time | Zero | Known, fixed node complexity |
| `configurable_fields` override | Request invocation time | Zero | Tenant plans, A/B tests, staging vs prod |
| Tiered router (heuristic/classifier) | Inside graph node | Low | Variable user query difficulty |
| Cascade (fast → escalate on low conf) | After fast model responds | Extra call on hard items | High-volume workloads mostly easy |

## 17. Key Takeaways

- Match each LangGraph node's model tier to its actual capability needs—not every node needs a frontier model.
- Use `init_chat_model(..., configurable_fields=...)` and `RunnableConfig` for safe runtime switching.
- Measure **cost per resolved task** and always back model downgrades with evals.
- Protect runtime overrides with an explicit allowlist.

## 18. Interview Questions & Answers

**Q1: How do you switch models dynamically per user/tenant without recompiling a LangGraph?**
> Use `init_chat_model(..., configurable_fields=("model", "model_provider", "temperature"))` or a tier registry keyed by `config["configurable"]["model_tier"]`. Validate the incoming override against an explicit allowlist before invoking the model.

**Q2: What is a model cascade, and when can it actually lose money?**
> A cascade runs a cheap fast model first and only calls an expensive reasoning model when confidence or verification fails. It saves money when most queries succeed on the first try; if a high fraction (e.g., >50–60%) escalate, you pay for *both* calls plus extra latency—routing directly to the stronger model is cheaper.

**Q3: Why should you measure "cost per resolved task" instead of just "$/1M tokens"?**
> A model that costs half as much per token but needs three retries or produces verbose 2x-longer outputs can be more expensive *and* slower than a slightly pricier model that solves the task cleanly in one shot.

**Q4: What risks exist when exposing `configurable_fields` directly to end-user API requests?**
> Without allowlisting, a client could request unauthorized or expensive models, pass invalid provider names causing runtime crashes, or bypass data-residency/privacy rules (e.g., switching a local-only task to a cloud endpoint).

**Q5: How do you safely downgrade a graph node from a frontier model to a smaller model?**
> Collect a representative eval dataset from the node's real traffic, benchmark accuracy/schema-validity on the frontier baseline, swap the model in the registry, and confirm quality stays above your acceptance threshold before shipping.

## 19. Official Documentation & References

- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
