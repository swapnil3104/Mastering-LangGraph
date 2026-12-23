# Notes — Corrective RAG (CRAG)

> Module: **11 — RAG with LangGraph** | Subtopic: **09 — Corrective RAG (CRAG)**

## 1. Introduction

Standard RAG blindly trusts whatever top-$k$ chunks the retriever returns. When those chunks are off-topic, stale, or packed with distracting boilerplate, the generator faithfully reproduces bad premises or fabricates bridges between unrelated facts. **Corrective Retrieval Augmented Generation (CRAG)** ([Yan et al., 2024, arXiv:2401.15884](https://arxiv.org/abs/2401.15884)) treats retrieval quality as *uncertain* and inserts an explicit grading, refinement, and web-fallback layer before generation.

## 2. What Is the Concept

CRAG introduces a lightweight **retrieval evaluator** that grades each retrieved document against the query and maps the overall confidence into **three corrective actions**:

1. **`correct` (High Confidence):** Retain relevant documents and run **knowledge refinement** (split into fine-grained sentence strips, discard distractors, recompose clean facts).
2. **`ambiguous` (Uncertain / Partial Coverage):** Retain the best internal strips *and* rewrite the query to augment them with **external web search** for complementary coverage.
3. **`incorrect` (Low Confidence / Off-Topic):** Discard poor internal documents, **transform/rewrite the query**, and rely on **web search** (or abstention if disabled/unavailable).

## 3. Why It Is Important

- **Protects Against Retrieval Failure:** Stops irrelevant top-$k$ noise from poisoning the LLM prompt.
- **Handles Incomplete Private Corpora:** Gracefully supplements missing or partial docs with external search only when needed.
- **Boosts Signal-to-Noise Ratio:** Strip-level **decompose-then-recompose** removes irrelevant sentences even inside a "good" document.
- **Plug-and-Play Layer:** Works in front of *any* retriever (BM25, dense, hybrid) and *any* generator without fine-tuning the generator.

## 4. Core Concepts & Terminology

- **Retrieval Evaluator:** Scorer assigning a confidence value in `[0, 1]` to each `(question, document)` pair.
- **Three-Way Action Trigger:** Threshold-based triage using upper threshold $\tau_{\text{high}}$ and lower threshold $\tau_{\text{low}}$:
  - `max_score >= tau_high` -> `correct`
  - `tau_low <= max_score < tau_high` -> `ambiguous`
  - `max_score < tau_low` -> `incorrect`
- **Decompose-then-Recompose (Knowledge Refinement):** Breaks documents into short sentences/strips, filters out irrelevant strips, and recomposes only supporting knowledge.
- **Query Rewrite for Web Search:** Reformulates conversational or jargon-heavy questions into concise search-engine queries before calling external search.
- **Web Fallback:** External search path filling gaps when local evidence is absent or insufficient.

## 5. How It Works Internally

In a LangGraph `StateGraph`:

1. **`retrieve`:** Fetches candidate documents from the internal knowledge base.
2. **`evaluate_docs`:** Scores every `(question, doc)` pair, computes the verdict (`correct` / `ambiguous` / `incorrect`), and retains docs above `tau_low`.
3. **Conditional Branch (`route_verdict`):**
   - `correct` -> `refine_knowledge` -> `generate`
   - `ambiguous` -> `refine_knowledge` -> `rewrite_and_web_search` -> `generate`
   - `incorrect` -> `rewrite_and_web_search` -> `generate`
4. **`refine_knowledge`:** Splits retained documents into sentence strips, scores each strip against the question, drops distractor sentences, and stores clean `refined_strips`.
5. **`rewrite_and_web_search`:** Transforms the question into a concise keyword query, runs external search (simulated offline here), and appends refined web strips.
6. **`generate`:** Synthesizes a grounded answer strictly from `refined_strips` with `[source:doc_id]` citations.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S((START)) --> RT["retrieve (internal KB)"]
    RT --> EV["evaluate_docs (CRAG grader)"]
    EV --> V{"verdict?"}
    V -- "correct" --> RF["refine_knowledge (strip filter)"]
    V -- "ambiguous" --> RF_A["refine_knowledge"]
    V -- "incorrect" --> RW["rewrite_for_web + web_search"]
    RF --> GEN["generate (cited)"]
    RF_A --> RW
    RW --> GEN
    GEN --> E((END))
```

## 7. Important APIs, Classes, Methods & Parameters

| API / Symbol | Package | Purpose & Key Parameters |
| :--- | :--- | :--- |
| `StateGraph` | `langgraph.graph` | Orchestrates retrieve -> evaluate -> refine/rewrite/web -> generate. |
| `add_conditional_edges(src, fn, path_map)` | `langgraph.graph` | Maps `correct`, `ambiguous`, and `incorrect` verdicts to distinct corrective routes. |
| `tau_high`, `tau_low` | Grader thresholds | Define confidence bands separating `correct`, `ambiguous`, and `incorrect`. |
| `with_structured_output` | `BaseChatModel` | Production pattern for scoring doc relevance deterministically (e.g., `score: float` or `binary_score`). |

## 8. Syntax & Code Explanations

```python
def triage_verdict(
    scores: list[float],
    tau_high: float = 0.65,
    tau_low: float = 0.30,
) -> Literal["correct", "ambiguous", "incorrect"]:
    if not scores:
        return "incorrect"
    best = max(scores)
    if best >= tau_high:
        return "correct"
    if best >= tau_low:
        return "ambiguous"
    return "incorrect"
```

- **Why three buckets instead of binary yes/no?** Real retrieval is often *partially* relevant—one internal paragraph covers background while missing a recent number. The `ambiguous` bucket preserves verified internal strips while letting web search fill the missing piece.

## 9. Step-by-Step Implementation

1. Define an internal corpus (including mixed-topic documents with distractor sentences to showcase refinement) and a simulated web index.
2. Implement `retrieve_node` returning top-2 internal docs.
3. Implement `evaluate_docs_node` scoring lexical/content-word overlap per doc and computing the 3-way `verdict`.
4. Implement `refine_knowledge_node` splitting retained docs into sentences and keeping only strips exceeding a strip relevance threshold.
5. Implement `rewrite_and_web_node` stripping filler words to build a concise search query, fetching matching web docs, and filtering web strips.
6. Wire the `StateGraph` and assert all three verdicts (`correct`, `ambiguous`, `incorrect`) plus distractor removal.

## 10. Practical Examples

See [code/01_corrective_rag.py](./code/01_corrective_rag.py). It runs offline with zero external API keys and demonstrates:

- `correct`: Internal doc matches strongly; refinement strips out unrelated distractor sentences without calling web search.
- `ambiguous`: Partial internal match; refinement keeps relevant internal sentences AND augments with web search.
- `incorrect`: Internal docs are off-topic; discards them, rewrites the query, and answers from web search.

## 11. Expected Output

*Illustrative output (the audit environment validates syntax with `py_compile`; `langgraph` is not preinstalled here):*

```text
[correct]   verdict=correct   | web_used=False | strips=1 | citations=['kb-hnsw']
            answer: HNSW builds a multi-layer proximity graph for fast approximate nearest neighbor search. [kb-hnsw]
[ambiguous] verdict=ambiguous | web_used=True  | strips=2 | citations=['kb-crag', 'web-crag']
[incorrect] verdict=incorrect | web_used=True  | strips=1 | citations=['web-raft']

All assertions passed!
```

## 12. Real-World Applications

- **Enterprise Research Assistants:** Falling back from internal wikis to curated web/regulator feeds when internal knowledge is incomplete.
- **Medical & Legal QA:** Stripping irrelevant clauses before passing high-precision evidence strips to generation.
- **Developer Docs Bots:** Answering questions about brand-new framework flags absent from yesterday's local index.
- **E-Commerce Support:** Discarding outdated product docs and augmenting with current release notes.

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Dramatically reduces bad-context hallucinations | Extra evaluator + refinement latency on every query |
| Strip-level refinement cuts prompt tokens & noise | External web fallback requires strict privacy/safety checks |
| Flexible 3-way triage handles partial knowledge gracefully | Thresholds (`tau_high`, `tau_low`) need calibration per retriever |
| Works with any retriever and generator | Unchecked web snippets can introduce low-authority noise |

## 14. Common Mistakes & Troubleshooting

- **Skipping Web Result Grading:** External web pages contain spam and SEO fluff; apply the same strip filtering (and domain allowlists) to web results too.
- **Forgetting to Clear Bad Internal Docs on `incorrect`:** Mixing discarded off-topic local docs into `generate` defeats the entire purpose of CRAG.
- **Sending Raw Conversational Questions to Web Search:** Queries like *"can you tell me what I asked about earlier?"* fail on search engines; rewrite to crisp keyword phrases first.
- **Leaking Confidential Prompts to Public Search:** Always apply PII/secret screening before triggering `web_search`.

## 15. Best Practices

- Keep a **domain allowlist** for web fallback sources in high-trust domains.
- Log `verdict`, `doc_scores`, `web_used`, and `kept_strip_count` for every run to spot internal corpus gaps (high `incorrect` rates reveal missing docs you should index!).
- Use a fast, lightweight model (or cross-encoder) for the retrieval evaluator to keep overhead low.
- Pair CRAG with **Self-RAG** groundedness checking ([10 — Self-RAG](../10-self-rag/README.md)) for maximum reliability.

## 16. Comparison with Related Concepts

| Feature | Adaptive RAG | Agentic RAG | Corrective RAG (CRAG) | Self-RAG |
| :--- | :--- | :--- | :--- | :--- |
| **When Check Runs** | Pre-retrieval | Pre + Post-retrieval | Post-retrieval | Pre + Post + Post-generation |
| **Primary Action** | Route query to source | Rewrite & retry tool | Refine strips / web fallback | Critique groundedness & utility |
| **Sentence Refinement** | No | Optional | **Core (decompose-recompose)** | No |
| **Handles Partial Docs** | Via multi-route | Via retry | **Explicit `ambiguous` path** | Via critique scores |

## 17. Key Takeaways

- CRAG evaluates retrieved documents *before* generation using **three-way triage** (`correct`, `ambiguous`, `incorrect`).
- **Decompose-then-recompose refinement** removes distractor sentences from kept docs, boosting precision and shrinking prompts.
- Web fallback rescues partial or failed internal retrieval—always guard it with privacy checks and source filtering.

## 18. Interview Questions & Answers

1. **Q: What are the three actions in the CRAG paper (`arXiv:2401.15884`)?**
   - **A:** **Correct** (refine kept internal documents via decompose-then-recompose), **Ambiguous** (combine refined internal knowledge with rewritten external web search), and **Incorrect** (discard internal docs, rewrite the query, and fall back to web search).

2. **Q: What is decompose-then-recompose knowledge refinement and why does it help?**
   - **A:** Even a relevant chunk often contains off-topic sentences or boilerplate. Splitting it into short strips, filtering out irrelevant strips, and recomposing only the supporting ones raises signal-to-noise ratio, reduces prompt tokens, and prevents distractor-induced errors.

3. **Q: Why monitor the distribution of `correct` / `ambiguous` / `incorrect` verdicts in production?**
   - **A:** A spike in `incorrect` verdicts tells you either your retriever is degrading or your internal corpus is missing coverage for new user topics—giving a direct signal of what documentation to write or re-index.

4. **Q: How do you safely incorporate web fallback in an enterprise deployment?**
   - **A:** Screen queries for PII/internal secrets before issuing external calls, restrict web search to trusted domain allowlists, label web citations clearly as external, and run strip-level relevance filtering on returned snippets before generation.

5. **Q: How would you combine Adaptive RAG, CRAG, and Self-RAG in one system?**
   - **A:** Start with Adaptive RAG to route trivial queries straight to direct answers and select the right local index. Apply CRAG after retrieval to grade, refine, and optionally fall back to web search. Finish with Self-RAG's post-generation groundedness/usefulness check before returning the final answer.

## 19. Official Documentation & References

- [Corrective Retrieval Augmented Generation (CRAG, arXiv:2401.15884)](https://arxiv.org/abs/2401.15884)
- [LangGraph Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag)
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
