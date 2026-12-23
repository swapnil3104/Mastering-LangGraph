# Notes — RAG Evaluation

> Module: **11 — RAG with LangGraph** | Subtopic: **11 — RAG Evaluation**

## 1. Introduction

Every architectural upgrade in this module—better loaders, smaller chunks, hybrid RRF, CRAG, Self-RAG—adds complexity, latency, or cost. Without **quantitative evaluation**, teams operate blind: tuning one prompt accidentally drops recall on older queries, or a hallucination slips past manual spot checks. Systematic **RAG evaluation** turns quality into measurable numbers and automated CI/CD release gates.

## 2. What Is the Concept

RAG evaluation decomposes system quality into **two decoupled layers** plus **citation integrity**:

1. **Retrieval Metrics (Did we find the right docs?):** `Hit Rate@K`, `Recall@K`, `Precision@K`, `MRR` (Mean Reciprocal Rank), and `NDCG@K`.
2. **Generation Metrics (Did we use them faithfully & usefully?):** `Faithfulness` (groundedness), `Answer Relevance`, and `Fact Coverage`.
3. **Citation Metrics (Are inline attributions real?):** Checking that every `[doc_id]` tag in the answer exists in the retrieved context.

## 3. Why It Is Important

- **Root-Cause Isolation:** Low `Recall@K` points to chunking/embeddings/retrieval; high `Recall@K` + low `Faithfulness` points to prompts/generation.
- **Safe Iteration:** A/B test two chunk sizes, embedding models, or rerankers objectively on a fixed golden dataset.
- **Prevents Silent Regressions:** CI release gates block PRs when faithfulness or recall drops below minimum thresholds.
- **Quantifies Latency & Cost Trade-Offs:** Shows whether adding a reranker or Self-RAG loop earns its extra milliseconds.

## 4. Core Concepts & Terminology

- **Golden Dataset:** Curated list of `(question, relevant_doc_ids, reference_answer/facts)` representing real user traffic (including hard negatives and multi-hop queries).
- **Hit Rate@K:** `1.0` if at least one relevant doc appears in top-$K$, else `0.0`.
- **Recall@K:** $\frac{|\text{Retrieved@K} \cap \text{Relevant}|}{|\text{Relevant}|}$ — measures coverage of all required evidence.
- **Precision@K:** $\frac{|\text{Retrieved@K} \cap \text{Relevant}|}{K}$ — measures signal-to-noise ratio of the context window.
- **MRR (Mean Reciprocal Rank):** Average of $\frac{1}{\text{rank of first relevant doc}}$ across queries; rewards pushing the right doc to rank 1.
- **RAG Triad:** Three core dimensions—*Context Relevance*, *Groundedness/Faithfulness*, and *Answer Relevance*.
- **Citation Validity:** Fraction of inline `[doc_id]` citations appearing in the retrieved document set (zero fabricated citations).
- **LLM-as-a-Judge:** Using a strong rubric-guided LLM to score faithfulness/relevance at scale (calibrated against human labels).

## 5. How It Works Internally

Modeling the evaluation harness itself as a **LangGraph `StateGraph`** makes scoring reproducible and extensible:

1. **`score_retrieval`:** Computes `hit_rate`, `recall@k`, `precision@k`, and `reciprocal_rank` for each sample in the dataset.
2. **`score_generation`:** Computes deterministic `faithfulness` (supported claim/number fraction), `answer_relevance` (question term coverage), and `citation_validity` (all `[doc_id]` tags verified).
3. **`aggregate_metrics`:** Averages metrics across the entire dataset into a summary dictionary.
4. **`gate_release`:** Compares aggregates against threshold targets (`min_recall`, `min_faithfulness`, `min_citation_validity`) and routes cleanly to `pass_gate` or `fail_gate` with explicit failure reasons.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S((START)) --> SR["score_retrieval (Recall/Precision/MRR)"]
    SR --> SG["score_generation (Faithfulness/Relevance/Citations)"]
    SG --> AG["aggregate_metrics"]
    AG --> GT{"All Thresholds Met?"}
    GT -- "Yes" --> PS["pass_gate (READY)"]
    GT -- "No" --> FL["fail_gate (BLOCKED + reasons)"]
    PS --> E((END))
    FL --> E
```

## 7. Important APIs, Classes, Methods & Parameters

| API / Symbol | Package | Purpose & Key Parameters |
| :--- | :--- | :--- |
| `StateGraph` | `langgraph.graph` | Chains retrieval scoring, generation scoring, aggregation, and release gating. |
| `add_conditional_edges` | `langgraph.graph` | Routes evaluation reports to `pass_gate` or `fail_gate`. |
| `re.findall(r"\[([^\]]+)\]", text)` | Python stdlib | Extracts inline `[doc_id]` citation markers for exact validity checking. |
| `GoldenSample` (dataclass) | Evaluation schema | Holds `sample_id`, `question`, `relevant_doc_ids`, `retrieved_doc_ids`, `retrieved_context`, `answer`. |

## 8. Syntax & Code Explanations

```python
def reciprocal_rank(retrieved_ids: list[str], relevant_ids: set[str]) -> float:
    for rank, doc_id in enumerate(retrieved_ids, start=1):
        if doc_id in relevant_ids:
            return 1.0 / rank
    return 0.0
```

- **Why track `MRR` in addition to `Recall@K`?** Two retrievers might both achieve `Recall@5 = 1.0`, yet one places the right document at **rank 1** (`MRR = 1.0`) while the other buries it at **rank 5** (`MRR = 0.2`). Ranking order matters deeply for LLM attention ("lost in the middle") and reranking validation.

## 9. Step-by-Step Implementation

1. Define a golden evaluation dataset covering clean answers, partial rankings, and a deliberately flawed candidate (missing doc + hallucinated number + fabricated citation).
2. Implement `score_retrieval_node` calculating `hit_rate`, `recall@k`, `precision@k`, and `mrr` per case.
3. Implement `score_generation_node` checking numeric fidelity, token faithfulness, answer relevance, and citation validity.
4. Implement `aggregate_metrics_node` computing rounded dataset means.
5. Implement `gate_release` checking configurable CI thresholds and outputting exact violation messages.
6. Run both a healthy `good_run` (passes gate) and a regressed `bad_run` (blocks gate with clear failure reasons) and assert both outcomes.

## 10. Practical Examples

See [code/01_rag_evaluation.py](./code/01_rag_evaluation.py). It computes all retrieval, generation, citation, and CI-gate metrics offline with zero API keys or external evaluation frameworks required.

In production, pair deterministic metrics (Recall@K, MRR, citation validity, exact number checks) with frameworks like **LangSmith**, **Ragas**, or **TruLens** for semantic claim-level LLM-as-a-Judge scoring—always validated against a sample of human annotations.

## 11. Expected Output

*Illustrative output (the audit environment validates syntax with `py_compile`; `langgraph` is not preinstalled here):*

```text
=== Run: healthy_baseline ===
Gate: PASSED | violations=[]
Metrics: {'recall_at_k': 1.0, 'precision_at_k': 0.5, 'hit_rate': 1.0, 'mrr': 1.0, 'faithfulness': 1.0, 'answer_relevance': 0.875, 'citation_validity': 1.0}

=== Run: regressed_candidate ===
Gate: FAILED | violations=['recall_at_k: 0.500 < 0.800', 'faithfulness: 0.611 < 0.850', 'citation_validity: 0.500 < 1.000']
Metrics: {'recall_at_k': 0.5, 'precision_at_k': 0.25, 'hit_rate': 0.5, 'mrr': 0.5, 'faithfulness': 0.611, 'answer_relevance': 0.625, 'citation_validity': 0.5}

All assertions passed!
```

## 12. Real-World Applications

- **CI/CD Regression Gates:** Running 50–200 golden cases on every prompt, chunker, or retriever PR.
- **Model & Vendor Benchmarking:** Comparing two embedding models or rerankers objectively on your own domain corpus.
- **Shadow Production Monitoring:** Sampling live traffic traces to catch faithfulness dips after corpus updates.
- **Failure Triage Dashboards:** Grouping bad production runs into *retrieval misses* vs. *hallucinations* vs. *bad citations*.

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Isolates retrieval bugs from generation bugs immediately | Curating realistic golden datasets takes upfront domain effort |
| Automates regression blocking before deployment | Token-overlap faithfulness misses subtle paraphrased contradictions |
| Exact citation & number checks run free in microseconds | LLM-as-a-Judge scores can exhibit verbosity/position/self bias |
| Clear executive metrics across versions | Static eval sets must evolve alongside new user query patterns |

## 14. Common Mistakes & Troubleshooting

- **Evaluating Only Final Answer Text:** Hides whether errors come from missing chunks or an unfaithful LLM. Always measure retrieval *and* generation separately.
- **Tiny Toy Eval Sets (5 Easy Questions):** Overfits to trivial phrasing; include hard negatives, typos, multi-doc queries, and out-of-scope abstention tests.
- **Trusting Uncalibrated LLM Judges Blindly:** Validate judge verdicts against 30–50 human-labeled examples to measure agreement.
- **Testing Abstention Blindly:** Don't forget negative test cases (`expected_abstain=True`)—otherwise a system that never abstains gets rewarded for guessing!

## 15. Best Practices

- Start with **30–50 diverse golden queries** covering direct lookups, exact codes, paraphrases, multi-doc questions, and unanswerable out-of-scope questions.
- Run **cheap deterministic metrics** (`Recall@K`, `MRR`, citation validity, number matching) on every commit and reserve LLM-as-a-Judge runs for nightly/PR gates.
- Keep your golden set **versioned in Git** right alongside prompts and graph code.
- Log **production failures** continuously and promote verified tricky cases into the golden set (**eval flywheel**).

## 16. Comparison with Related Concepts

| Metric / Layer | Measures | Needs Reference Answer? | Needs Relevant Doc IDs? |
| :--- | :--- | :--- | :--- |
| **Recall@K / Hit Rate@K** | Coverage of required docs | No | Yes |
| **MRR / NDCG@K** | Ranking quality of retrieved docs | No | Yes |
| **Faithfulness (Groundedness)** | Claim support by retrieved context | No | No |
| **Answer Relevance** | How well answer addresses question | No | No |
| **Citation Validity** | Every `[doc_id]` exists in retrieved set | No | No |
| **Abstention Accuracy** | Refuses correctly on unanswerable queries | Label (`should_abstain`) | No |

## 17. Key Takeaways

- Evaluate **retrieval** (`Recall@K`, `Precision@K`, `MRR`), **generation** (`Faithfulness`, `Answer Relevance`), and **citation validity** independently.
- Pair deterministic checks with calibrated judges inside automated **CI/CD release gates**.
- Continuously feed real production failure cases back into your versioned golden dataset.

## 18. Interview Questions & Answers

1. **Q: If users complain your RAG bot gives wrong answers, how do you diagnose retrieval vs. generation?**
   - **A:** Measure `Recall@K` and `MRR` first. If the right document isn't in the retrieved context, fix indexing, chunking, embeddings, or hybrid retrieval. If the right document *is* present (high `Recall@K`) yet the answer is wrong or fabricated (low `Faithfulness`), fix prompts, context formatting, reranking, or add Self-RAG groundedness checks.

2. **Q: Why isn't `Recall@K` alone sufficient to evaluate a retriever?**
   - **A:** `Recall@K` ignores ranking order and noise. A retriever putting the right doc at rank 5 surrounded by 4 distractors ties a retriever putting it cleanly at rank 1. Pairing `Recall@K` with `Precision@K` and `MRR` (or `NDCG@K`) captures both order and signal-to-noise ratio.

3. **Q: How do you test an unanswerable / out-of-scope query in a RAG evaluation set?**
   - **A:** Label it with `should_abstain=True` and empty `relevant_doc_ids`. Pass it if the system invokes the abstention branch without fabricating citations or guessing facts—measuring both false-answer rate and unnecessary-abstention rate on answerable queries.

4. **Q: What are the key biases to watch for when using LLM-as-a-Judge?**
   - **A:** Verbosity bias (preferring longer answers), position bias (favoring the first option in pairwise comparisons), and self-preference bias (preferring outputs from the same model family). Mitigate with clear binary/rubric criteria, randomized order, deterministic pre-checks, and human-label calibration.

5. **Q: What is the difference between faithfulness and factual correctness?**
   - **A:** **Faithfulness** checks whether an answer strictly matches the *retrieved context* (even if the context itself is outdated). **Factual correctness** checks whether the answer matches *ground-truth reality*. You need both: corpus audits keep documents accurate, while faithfulness keeps generation honest to those documents.

## 19. Official Documentation & References

- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag)
- [LangGraph Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag)
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
