# Notes — Routing

> Module: **04 — Workflows & Control Flow** | Subtopic: **03 — Routing**

---

## 1. Introduction

Not all requests deserve the same prompt, toolset, or business logic. A billing refund question needs invoice lookups and strict policy templates; a technical bug needs logs and troubleshooting steps; a sales inquiry needs pricing tiers; and an unclear message needs clarification or human triage.

**Routing** is the workflow pattern that classifies each incoming request and directs it to the **one specialized pipeline** best suited to handle it. It is one of the five foundational agentic workflow patterns highlighted in LangGraph's official Workflows & Agents guide.

---

## 2. What Is the Concept?

Routing consists of three decoupled parts:

1. **Classifier Node:** Inspects the request (via deterministic rules, embeddings, regexes, or an LLM with structured output) and writes a classification record to state: `route`, `confidence`, and `classification_reason`.
2. **Router Function (`add_conditional_edges`):** A tiny pure function that checks `confidence` against a threshold and maps `route` to a target specialist via `path_map`—falling back safely when confidence is too low or the label is unrecognized.
3. **Specialist Handlers:** Independent nodes (or subgraphs!) tailored to each category, each owning its own prompt, tools, or business rules.

Because the graph topology depends only on the `route` label, you can start with a fast offline rule-based classifier and later swap in an LLM classifier without modifying a single edge or specialist.

---

## 3. Why It Is Important

- **Higher accuracy through specialization:** A narrow specialist prompt/handler consistently outperforms a giant "do everything" prompt.
- **Cost & latency optimization:** Route simple queries to cheap deterministic handlers or small models; reserve expensive reasoning models only for complex technical routes.
- **Clear failure handling:** Explicit `fallback` / `general_triage` routes catch low-confidence or out-of-scope requests gracefully instead of hallucinating answers.
- **Maintainability:** Adding a new department (e.g., `legal`) means adding one node, one `Literal` entry, and one `path_map` entry—existing handlers stay untouched.

---

## 4. Core Concepts & Terminology

| Term | Meaning |
| :--- | :--- |
| **Classifier Node** | Node that inspects input and records `route`, `confidence`, and optional rationale into state. |
| **Dispatch Router** | Pure function reading `route` and `confidence` to pick the next node key. |
| **Specialist Node / Subgraph** | Dedicated handler optimized for one category of input. |
| **Confidence Threshold** | Minimum score (e.g., `0.60`) required before trusting the predicted specialist route. |
| **Fallback Route** | Safe default handler for low-confidence, tied, or out-of-domain inputs. |
| **Hierarchical Routing** | Two-stage routing: coarse domain router first (e.g., `engineering`), then fine-grained sub-router (e.g., `frontend` vs `infra`). |
| **Single-Dispatch vs Multi-Dispatch** | Routing selects *one* best handler; parallel fan-out runs *multiple* handlers simultaneously (see [04-parallel-execution](../04-parallel-execution/README.md)). |

---

## 5. How It Works Internally

1. **Superstep 1 (`classify_ticket`):** The classifier node runs, scores every candidate intent, chooses the top intent and confidence score, and writes `{"route": ..., "confidence": ..., "route_reason": ...}` to state.
2. **Branch Evaluation:** The conditional edge invokes `select_specialist(state)`. It checks:
   - Is `confidence >= MIN_CONFIDENCE`?
   - Is `route` in the known handler set?
   If either check fails, it returns `"fallback"`.
3. **Superstep 2 (Specialist):** Only the single chosen specialist node executes. Unselected specialists are **never invoked** and incur zero latency or token cost.
4. **Superstep 3 (`format_reply` / `END`):** Optionally normalizes the specialist's output into a consistent response envelope (SLA, queue, response text, metadata) before ending.

Because the classifier's decision is written to state, every checkpoint and trace records *why* a ticket took a specific path—essential for auditing and evaluating routing accuracy.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    S(["START"]) --> C["classify_ticket<br/>(writes route, confidence)"]
    C -->|"billing (conf >= 0.5)"| B["handle_billing"]
    C -->|"technical (conf >= 0.5)"| T["handle_technical"]
    C -->|"sales (conf >= 0.5)"| SA["handle_sales"]
    C -->|"fallback / low conf"| F["handle_fallback"]
    B --> R["format_response"]
    T --> R
    SA --> R
    F --> R
    R --> E(["END"])
```

---

## 7. Important APIs, Classes, Methods & Parameters

- **`TypedDict` + `Literal`** for strict route contracts:
  ```python
  RouteName = Literal["billing", "technical", "sales", "fallback"]
  ```
- **`StateGraph.add_conditional_edges(source, path, path_map)`** — Maps every `RouteName` to its specialist node.
- **In LLM-backed graphs (Preview for Module 05):** `model.with_structured_output(RouteDecision)` produces validated `{route, confidence, reason}` objects inside the classifier node.
- **Alternative with `Command` (Module 04.08):** A classifier node can return `Command(update={"route": r, "confidence": c}, goto=target)` directly if you prefer node-local navigation without a separate router function.

---

## 8. Syntax & Code Explanations

### Deterministic Multi-Intent Scoring with Confidence
```python
ROUTE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "billing": ("invoice", "refund", "charge", "payment", "subscription"),
    "technical": ("error", "crash", "bug", "timeout", "500", "api"),
    "sales": ("pricing", "quote", "enterprise", "demo", "discount"),
}
```
Scoring matches per category gives you two huge benefits over naive `if "refund" in text`:
1. You get a natural **confidence** value (e.g., margin between top score and runner-up).
2. Ties (`billing=1, technical=1`) automatically produce low confidence and route to `fallback` instead of silently picking whichever `if` came first!

### Confidence-Gated Dispatch Function
```python
def select_specialist(state: TicketState) -> RouteName:
    if state["confidence"] < 0.5:
        return "fallback"
    route = state["route"]
    if route in {"billing", "technical", "sales"}:
        return route
    return "fallback"
```
Notice how defensive this is: even if a future classifier emits an unknown string or low confidence, execution degrades safely to `"fallback"`.

---

## 9. Step-by-Step Implementation

1. **Define the closed set of routes** with `Literal[...]` including an explicit `"fallback"` option.
2. **Design the state schema** with input (`message`), classification metadata (`route`, `confidence`, `route_reason`), and standardized output fields (`queue`, `response`, `priority`).
3. **Implement the classifier node** cleanly behind a single function boundary (making it trivial to swap rules ↔ ML ↔ LLM later).
4. **Write the pure dispatch router** enforcing a confidence threshold and safe fallback.
5. **Implement independent specialist nodes** that each return the same standardized output keys.
6. **Wire `classify -> conditional_edges -> specialists -> format_response -> END`.**
7. **Evaluate on a labeled test suite** covering clear intents, multi-intent ties, empty/ambiguous inputs, and unknown terms.

---

## 10. Practical Examples (`langgraph>=1.0.0`)

See the full runnable offline example in [code/01_routing.py](./code/01_routing.py). It classifies support tickets using deterministic keyword scoring with tie-aware confidence calculation and dispatches to `handle_billing`, `handle_technical`, `handle_sales`, or `handle_fallback`.

---

## 11. Expected Output

> **Note:** Output below is **illustrative** (`langgraph` is not preinstalled in the audit environment; run `python code/01_routing.py` with `langgraph>=1.0.0` to observe live output).

```text
=== Support Ticket Routing Results ===
  route=billing   conf=1.00 queue=BILLING-OPS  | 'I need a refund for a duplicate invoice charge'
  route=technical conf=1.00 queue=ENG-SUPPORT  | 'Our API request fails with a 500 timeout error'
  route=sales     conf=1.00 queue=SALES-DESK   | 'Can we get an enterprise pricing quote and demo?'
  route=fallback  conf=0.30 queue=GENERAL-TRIAGE | 'Hello, I have a quick question about my account'
  route=fallback  conf=0.45 queue=GENERAL-TRIAGE | 'Invoice timeout on my account'

All assertions passed.
```

---

## 12. Real-World Applications

- **Customer support triage:** Dispatching tickets across billing, technical support, security, sales, and human escalation.
- **Model tier routing (LLM cost control):** Sending FAQs to a fast small model, coding tasks to a code specialist, and complex reasoning to a frontier model.
- **Enterprise assistant hubs:** Routing employee queries to HR policy, IT helpdesk, legal compliance, or analytics SQL subgraphs.
- **Multi-language processing:** Detecting input language first, then routing to locale-specific pipelines.
- **Document classification:** Sending invoices, contracts, and resumes to completely different extraction schemas.

---

## 13. Advantages & Limitations

### Advantages
- **Separation of concerns:** Classification logic, dispatch policy, and specialist execution evolve independently.
- **Lower cost & latency:** Only one specialist executes per request.
- **Safe ambiguity handling:** Ties and low-confidence inputs land cleanly in a fallback/triage queue.
- **Easy A/B testing:** Swap classifier implementations (rules vs LLM) while holding downstream handlers constant.

### Limitations
- **Single-winner bottleneck:** Pure routing picks *one* handler; genuinely multi-domain requests (e.g., "fix my API bug *and* refund my invoice") need multi-label parallel fan-out ([04-parallel-execution](../04-parallel-execution/README.md)) or an orchestrator ([10-workflow-design-patterns](../10-workflow-design-patterns/README.md)).
- **Classification errors cascade:** A misrouted ticket gets answered by the wrong specialist unless specialists can re-route (e.g., via `Command`).
- **Threshold tuning required:** Setting `MIN_CONFIDENCE` too high sends too much traffic to fallback; too low increases misroutes.

---

## 14. Common Mistakes & Troubleshooting

1. **Order-dependent `if/elif` matching causing silent bias:**
   - If `"billing"` is checked before `"technical"`, a ticket saying `"invoice error timeout"` always goes to billing. Score all categories first and detect ties.
2. **Omitting a fallback route:**
   - Without `"fallback"`, ambiguous inputs either crash on unknown route keys or get forced into an inappropriate specialist.
3. **Inconsistent output schemas across specialists:**
   - Make every specialist return the same envelope keys (`queue`, `response`, `priority`) so the downstream formatter never crashes with `KeyError`.
4. **Hardcoding routing logic inside every specialist:**
   - Keep initial classification centralized so route decisions are logged in one predictable place.
5. **Forgetting to evaluate router precision/recall:**
   - Maintain a small golden set of labeled utterances (including ambiguous edge cases) and assert routing accuracy whenever keywords or prompts change.

---

## 15. Best Practices

- **Persist classification metadata** (`route`, `confidence`, `route_reason`) in state for observability and analytics.
- **Keep `classify` swappable:** Return a normalized contract whether powered by regexes, embeddings, a fine-tuned classifier, or an LLM.
- **Design an explicit `fallback` handler** that asks clarifying questions or escalates to a human queue.
- **Start with deterministic rules** for high-precision keywords, then reserve LLM classification only for ambiguous cases (hybrid routing).
- **Track route distribution metrics** in production to catch drift or over-triggered fallbacks.

---

## 16. Comparison with Related Concepts

| Pattern | Branches Executed | Typical Decision Input | Best Used When |
| :--- | :--- | :--- | :--- |
| **Conditional Workflow** | 1 | Boolean flag / numeric threshold | Simple binary or tiered policy checks |
| **Routing** | 1 (+ fallback) | Categorical intent / domain label | Dispatching to specialized handlers/models/subgraphs |
| **Parallel Execution** | All branches | Fixed set of independent tasks | Running multiple perspectives or checks simultaneously |
| **Orchestrator-Worker** | Dynamic *N* workers | Task decomposition plan | Request requires multiple unknown sub-tasks |

---

## 17. Key Takeaways

- Routing follows the **Classify → Dispatch (with confidence gate) → Specialist → Normalize** pattern.
- Store `route` and `confidence` in state inside the classifier node; keep the conditional edge router pure.
- Tie detection and a dedicated `fallback` route prevent silent misroutes on ambiguous inputs.
- Swapping rule-based vs LLM classifiers is effortless when the graph topology depends only on the `route` contract.

---

## 18. Interview Questions & Answers

**Q1. What is the difference between a conditional workflow and the routing workflow pattern?**  
Both use `add_conditional_edges`, but conditional workflows typically branch on control flags or thresholds (valid/invalid, risk tier), whereas routing specifically classifies unstructured or multi-category inputs into a closed set of intents and dispatches to independent specialized handlers (with a fallback).

**Q2. How do you handle multi-intent inputs (e.g., a ticket mentioning both "invoice" and "500 error") in a routing graph?**  
There are three strategies: (a) detect a tie/low confidence and route to a general triage/fallback handler, (b) use priority rules if one domain is strictly more urgent (e.g., security > billing), or (c) move from single-winner routing to multi-label parallel fan-out where both specialists run and a merger synthesizes the combined response.

**Q3. Why should confidence be computed and stored in state rather than discarded after routing?**  
Storing `confidence` and `route_reason` in state gives you audit trails, enables downstream SLA/escalation decisions, allows evaluation dashboards to track misroutes, and supports checkpoint replay debugging.

**Q4. How do you keep a routing graph resilient if an LLM classifier hallucinates an invalid route label?**  
Constrain the LLM with structured output (`Literal[...]`) **and** defend in the Python dispatch function by verifying membership in the valid route set—defaulting any unknown label to `"fallback"`.

**Q5. When should you use hierarchical (two-stage) routing instead of a single flat 20-way router?**  
When the number of specialists grows large (typically > 6–8) or categories have natural groupings. A coarse first-stage router keeps classification accuracy high and allows each department to maintain its own sub-router independently (often as a subgraph).

---

## 19. Official Documentation & References

- [Workflows and Agents Guide](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Graph API — Use Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Graph API — Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
