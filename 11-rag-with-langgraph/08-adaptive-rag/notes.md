# Notes — Adaptive RAG

> Module: **11 — RAG with LangGraph** | Subtopic: **08 — Adaptive RAG**

## 1. Introduction

Production search assistants receive wildly different questions in the same chat box:

- *"What is 15% of 200?"* (needs no retrieval)
- *"How does our deployment rollback policy work?"* (needs private vector KB)
- *"What does error code ERR-503 mean?"* (needs exact lexical lookup)
- *"What was announced in LangGraph's latest release today?"* (needs live web search)

Running every question through the heaviest multi-hop pipeline destroys latency and budget; running every question through a single vector store misses fresh facts and exact codes. **Adaptive RAG** dynamically selects the lightest, most accurate strategy for each query.

## 2. What Is the Concept

Adaptive RAG places a **query analyzer / router** at the front of a LangGraph `StateGraph`. Based on query intent, entity patterns, freshness cues, and complexity, the router dispatches execution to one of several specialized retrieval (or no-retrieval) branches before converging at a grounded generator.

## 3. Why It Is Important

- **Optimizes Latency & Cost:** Simple questions skip retrieval entirely; single-hop lookups avoid expensive web searches.
- **Improves Accuracy by Matching Source to Need:** Fresh/public facts go to web search; private policy goes to the internal vector store; exact IDs hit keyword indexes.
- **Enables Graceful Fallback:** If the primary route returns weak evidence (or router confidence is low), LangGraph can fall back cleanly to another branch.
- **Clear Analytics:** Tracking route distribution (`% direct`, `% vector`, `% keyword`, `% web`) reveals how users actually use your system.

## 4. Core Concepts & Terminology

- **Query Routing:** Classifying a query into discrete execution paths (`direct`, `vectorstore`, `keyword`, `web_search`).
- **Complexity-Aware Retrieval:** Matching strategy depth (no retrieval -> single-step -> iterative/multi-hop) to question difficulty (as introduced in Jeong et al., 2024, *Adaptive-RAG*).
- **Freshness Detection:** Identifying temporal cues (`"today"`, `"latest"`, `"2026"`, `"current price"`) that static vector indexes cannot reliably answer.
- **Exact-Token Signals:** Regex patterns for SKUs, error codes (`ERR-503`), ticket IDs (`JIRA-42`), or versions that favor lexical lookup.
- **Fallback Route:** Safe secondary path (e.g., hybrid search or abstention) triggered when classifier confidence is low or a branch yields empty results.

## 5. How It Works Internally

1. **`analyze_and_route`:** Inspects the query using fast deterministic rules (regex for codes/freshness/direct) and/or a lightweight classifier model returning `(route, reason, confidence)`.
2. **Conditional Dispatch:** LangGraph's `add_conditional_edges` sends execution to exactly one branch:
   - `direct_answer`: Answers timeless logic/math/general prompts with zero retrieval.
   - `keyword_lookup`: Searches exact tokens/error codes in an inverted/lexical index.
   - `vector_retrieve`: Runs semantic cosine lookup on the private knowledge base.
   - `web_search`: Queries live external search (mocked offline in our script).
3. **Convergence (`synthesize`):** Formats any retrieved evidence uniformly with `[source:doc_id]` citations and synthesizes the final response.
4. **Optional Post-Route Fallback:** If a local branch returns zero docs, escalate once to `web_search` or safe abstention.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S((START)) --> RT["classify_query"]
    RT -- "direct" --> DIR["direct_answer"]
    RT -- "keyword" --> KW["keyword_lookup"]
    RT -- "vectorstore" --> VS["vector_retrieve"]
    RT -- "web_search" --> WB["web_search (fallback/fresh)"]
    KW --> CK{"Found Evidence?"}
    VS --> CK
    CK -- "Yes" --> SYN["synthesize_answer"]
    CK -- "No" --> WB
    WB --> SYN
    DIR --> E((END))
    SYN --> E
```

## 7. Important APIs, Classes, Methods & Parameters

| API / Symbol | Package | Purpose & Key Parameters |
| :--- | :--- | :--- |
| `StateGraph` | `langgraph.graph` | Hosts parallel-capable heterogeneous branches converging on `synthesize`. |
| `add_conditional_edges(src, router, path_map)` | `langgraph.graph` | Dispatches to `direct_answer`, `keyword_lookup`, `vector_retrieve`, or `web_search`. |
| `Literal[...]` | `typing` | Documents and type-checks the finite set of valid route names. |
| `with_structured_output(RouteSchema)` | `BaseChatModel` | Production pattern for forcing reliable LLM route classification. |

## 8. Syntax & Code Explanations

```python
from typing import Literal, TypedDict

Route = Literal["direct", "keyword", "vectorstore", "web_search"]


class AdaptiveRAGState(TypedDict):
    question: str
    route: Route
    route_reason: str
    source_used: str
    documents: list[dict[str, str]]
    fallback_triggered: bool
    answer: str
```

- **Why keep `route_reason`?** Explaining *why* a query hit `web_search` instead of `vectorstore` makes evaluation and misclassification debugging effortless.
- **Why track `fallback_triggered`?** Lets you measure how often your router misjudges local corpus coverage and escalates to external search.

## 9. Step-by-Step Implementation

1. Build three tiny offline sources: an exact-code dictionary (`KEYWORD_DOCS`), a private semantic KB (`VECTOR_DOCS` with TF/token cosine similarity), and a simulated fresh index (`WEB_DOCS`).
2. Implement `classify_query_node` assigning `route` (`direct`, `keyword`, `vectorstore`, or `web_search`) plus `route_reason`.
3. Implement each branch node returning standardized `documents` and `source_used`.
4. Add a `check_local_evidence` conditional edge that escalates empty local hits to `web_search` (marking `fallback_triggered=True`).
5. Converge all retrieval paths into `synthesize_node` attaching citations.
6. Test all four primary routes plus a local-miss fallback query with assertions.

## 10. Practical Examples

See [code/01_adaptive_rag.py](./code/01_adaptive_rag.py). It runs five test queries offline—direct greeting/math, exact error code (`ERR-503`), private policy vector lookup, live/latest web query, and a local KB miss falling back to web search.

In production, pair fast deterministic pre-rules (regex for error codes/IDs) with a small, fast LLM classifier (`with_structured_output`) for ambiguous natural-language queries.

## 11. Expected Output

*Illustrative output (the audit environment validates syntax with `py_compile`; `langgraph` is not preinstalled here):*

```text
[direct]   route=direct      | source=none     | fallback=False
[keyword]  route=keyword     | source=keyword  | fallback=False | docs=['ERR-503']
[vector]   route=vectorstore | source=vector   | fallback=False | docs=['policy-deploy']
[web]      route=web_search  | source=web      | fallback=False | docs=['web-release-2026']
[fallback] route=vectorstore | source=web      | fallback=True  | docs=['web-langgraph']

All assertions passed!
```

## 12. Real-World Applications

- **Enterprise Copilots:** Separating internal HR/engineering vector lookups from public web news and SQL ticket lookups.
- **Customer Support Bots:** Routing order-ID lookups directly to exact database queries while sending "how-to" guides to vector search.
- **Developer Assistants:** Routing stack traces and error codes to exact keyword indexes and conceptual questions to semantic docs.
- **Cost-Sensitive SaaS Apps:** Avoiding unnecessary retriever and LLM calls on simple greetings or static FAQ responses.

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Cuts average latency & cost across mixed workloads | Router errors can send a query to the wrong index (mitigate with fallback!) |
| Matches exact IDs, private docs, and fresh news accurately | Requires labeled routing eval sets to tune thresholds |
| Modular: add new data sources by adding one node + edge | Slightly more graph plumbing than single-store RAG |
| Transparent `route_reason` simplifies observability | Ambiguous multi-domain queries may need parallel fan-out |

## 14. Common Mistakes & Troubleshooting

- **No Fallback When Local Retrieval Fails:** A misclassified query that hits `vectorstore` and finds nothing should gracefully escalate (or abstain), not crash.
- **Routing Private Questions to Public Web Search:** Never leak sensitive internal prompts, secrets, or customer data to third-party web search APIs! Add privacy/PII guards before calling external search.
- **Using a Heavy Frontier Model Just to Route:** Adds hundreds of milliseconds before retrieval even starts; combine fast regex/keyword heuristics with a small classifier.
- **Overlapping Unclear Route Labels:** If the classifier can't distinguish `"docs"` from `"wiki"`, merge them or clarify route descriptions with few-shot examples.

## 15. Best Practices

- Start with **2–4 crisp, mutually exclusive routes** before adding niche specialists.
- Put **cheap deterministic rules first** (exact error-code regex, explicit greetings), then invoke an LLM classifier only when ambiguous.
- Add **privacy gating** so internal identifiers/PII never route to external web search.
- Track a **routing confusion matrix** in your evaluation suite ([11 — RAG Evaluation](../11-rag-evaluation/README.md)).

## 16. Comparison with Related Concepts

| Pattern | Main Question Answered | Typical Routing Target |
| :--- | :--- | :--- |
| **Adaptive RAG** | *Which source / depth fits this query?* | `direct`, `keyword`, `vectorstore`, `web_search` |
| **Agentic RAG** | *Should I call retrieval again with a better query?* | Tool-call & rewrite loop |
| **Corrective RAG (CRAG)** | *Are the docs I just fetched actually relevant?* | Refine, rewrite, or web fallback |
| **Self-RAG** | *Is retrieval needed, and is my answer grounded?* | Reflection gates & regeneration |

## 17. Key Takeaways

- Adaptive RAG optimizes **accuracy, cost, and latency** by routing each query to the simplest strategy capable of answering it.
- Combine fast deterministic rules with lightweight classification, enforce privacy boundaries on web search, and back up local routes with explicit fallbacks.

## 18. Interview Questions & Answers

1. **Q: How does Adaptive RAG differ from Corrective RAG (CRAG)?**
   - **A:** Adaptive RAG makes its decision **before** retrieval—routing the query to the best source/complexity path (`direct`, `keyword`, `vector`, `web`). CRAG makes its decision **after** retrieval—grading fetched documents as Correct, Ambiguous, or Incorrect and triggering web fallback or refinement when retrieval fails. Production graphs often combine both.

2. **Q: What security risk arises when adding a `web_search` route to an enterprise RAG app?**
   - **A:** Confidential internal project names, customer emails, or proprietary code pasted in a user query could leak to an external search provider. Mitigate by running PII/secret redaction and policy checks before allowing external search routing.

3. **Q: How do you handle queries that fall into two routes (e.g., internal policy + latest regulation)?**
   - **A:** Add a `"hybrid_multi"` route that fans out in parallel to both `vector_retrieve` and `web_search`, merges outputs into `synthesize`, and attributes each claim to its respective source.

4. **Q: Why combine rule-based heuristics with an LLM classifier instead of using only an LLM?**
   - **A:** Heuristics handle obvious patterns (greetings, `ERR-\d+` codes, ticket IDs) in microseconds at zero token cost and 100% determinism, reserving LLM classification only for nuanced natural-language intent.

5. **Q: How do you evaluate an Adaptive RAG router?**
   - **A:** Build a labeled dataset of `(question, expected_route)` pairs and track routing accuracy, per-class precision/recall (confusion matrix), fallback trigger rate, and end-to-end latency/cost savings compared to always running the heaviest pipeline.

## 19. Official Documentation & References

- [LangGraph Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag)
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
