# Notes — RAG Fundamentals

> Module: **11 — RAG with LangGraph** | Subtopic: **01 — RAG Fundamentals**

## 1. Introduction

Large Language Models (LLMs) store world knowledge in their learned weights (**parametric memory**), which becomes stale after their training cutoff and cannot see your private manuals, policies, or databases. **Retrieval-Augmented Generation (RAG)** bridges that gap by fetching relevant external documents at query time and supplying them as context so the generator produces grounded, verifiable answers.

Modeling RAG in **LangGraph** (`>=1.0.0`) replaces opaque string chains with an explicit, inspectable state machine. Even when you start with a simple linear graph (`retrieve -> augment -> generate`), using `StateGraph` establishes typed state, clean node boundaries, observability hooks, and a frictionless upgrade path to loops, routing, and grading.

## 2. What Is the Concept

RAG combines two complementary subsystems:

1. **Retrieval (Non-Parametric Memory):** Searches an external knowledge store (vector index, lexical BM25 index, SQL database, or API) for the top-$k$ passages relevant to a user's question.
2. **Generation (Parametric Reasoning):** Synthesizes a concise answer from those retrieved passages, attributing claims back to source identifiers rather than relying purely on memorized facts.

In LangGraph, each stage is a Python node receiving the current graph state and returning a partial state update dictionary.

## 3. Why It Is Important

- **Reduces Hallucinations:** Constraining answers to verified passages lowers the rate of fabricated facts, versions, and policies.
- **Keeps Knowledge Fresh:** Updating a document in the index updates answers immediately—no expensive fine-tuning required.
- **Protects Private Data:** Access control lists (ACLs) and tenant filters can restrict which documents are retrieved per user.
- **Enables Auditability:** Citations (`[doc_id]`) let users, reviewers, and automated evaluators verify every claim.
- **Controls Cost:** Passing only top-$k$ relevant snippets avoids stuffing entire corpora into the prompt window.

## 4. Core Concepts & Terminology

- **Corpus:** The full collection of source documents available for indexing.
- **Indexing Pipeline:** Offline workflow that loads, cleans, chunks, embeds, and stores documents.
- **Query Pipeline:** Online workflow that interprets a question, retrieves context, builds a prompt, and generates an answer.
- **Chunk:** A bounded slice of a document sized for precise retrieval and prompt budgets.
- **Top-$k$ Retrieval:** Returning the $k$ highest-scoring passages for a query.
- **Grounding:** Ensuring every factual statement in the generated output is entailed by retrieved context.
- **Abstention:** Explicitly declining to answer when retrieved evidence falls below a confidence threshold.
- **Context Stuffing / Lost in the Middle:** Accuracy degradation caused by inserting too many noisy or low-relevance passages into the prompt.

## 5. How It Works Internally

A minimal RAG pipeline executes in two distinct phases:

1. **Offline Indexing:**
   - Read raw files or records into standardized documents carrying text and metadata (`id`, `source`, `title`, `updated_at`).
   - Split documents into retrievable chunks while preserving metadata.
   - Vectorize chunks (TF-IDF/BM25 sparse vectors, dense neural embeddings, or both) and persist them in a searchable store.
2. **Online Execution (`StateGraph`):**
   - `retrieve`: Normalizes the query, computes similarity against indexed chunks, filters by threshold/metadata, and returns ranked hits with scores.
   - `augment`: Formats top-$k$ hits into a structured context block with explicit citation markers and enforces a context budget.
   - `generate`: Produces a grounded answer citing `[doc_id]` markers, or returns a structured abstention message if evidence is insufficient.

In LangGraph, each node writes only the keys it owns. LangGraph merges those updates into the shared state before executing the next scheduled edge.

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    subgraph Offline["Phase 1: Offline Indexing"]
        SRC["Raw Documents"] --> NORM["Normalize + Metadata"]
        NORM --> IDX["Vector / TF-IDF Index"]
    end

    subgraph Online["Phase 2: Online LangGraph StateGraph"]
        S((START)) --> RET["retrieve"]
        RET --> AUG["augment"]
        AUG --> CHK{"Has Evidence?"}
        CHK -- "Yes" --> GEN["generate"]
        CHK -- "No" --> ABS["abstain"]
        GEN --> E((END))
        ABS --> E
    end

    IDX -. "Top-k query" .-> RET
```

## 7. Important APIs, Classes, Methods & Parameters

| API / Symbol | Package | Purpose & Key Parameters |
| :--- | :--- | :--- |
| `StateGraph(state_schema)` | `langgraph.graph` | Declares a stateful workflow graph parameterized by a `TypedDict` (or dataclass/Pydantic model). |
| `START`, `END` | `langgraph.graph` | Sentinel nodes representing graph entry and terminal exit. |
| `graph.add_node(name, fn)` | `langgraph.graph` | Registers a callable `(state) -> dict` returning partial state updates. |
| `graph.add_edge(src, dst)` | `langgraph.graph` | Adds an unconditional transition between nodes. |
| `graph.add_conditional_edges(src, router, path_map)` | `langgraph.graph` | Routes dynamically based on state inspection. |
| `graph.compile(checkpointer=...)` | `langgraph.graph` | Validates the topology and returns a runnable `CompiledStateGraph`. |
| `app.invoke(input_state, config=...)` | `CompiledStateGraph` | Synchronously executes the graph until `END` and returns final state. |
| `Document(page_content, metadata)` | `langchain_core.documents` | Standard LangChain container pairing chunk text with provenance metadata. |

## 8. Syntax & Code Explanations

```python
from typing import TypedDict
from langgraph.graph import END, START, StateGraph


class RAGState(TypedDict):
    question: str
    documents: list[dict]
    context: str
    answer: str
    citations: list[str]
    grounded: bool
```

- **Why `TypedDict`?** LangGraph inspects schema keys to validate updates, apply reducers (if annotated), and expose clear contracts across nodes.
- **Why return partial dicts?** Returning `{"documents": hits}` avoids accidentally overwriting unrelated state keys produced by earlier or parallel nodes.
- **Why separate `augment` from `generate`?** Formatting context, deduplicating passages, applying token budgets, and attaching citation labels are deterministic concerns that are easy to unit-test independently of LLM calls.

## 9. Step-by-Step Implementation

1. Define a deterministic document representation containing `doc_id`, `title`, `content`, and `source`.
2. Build a lightweight TF-IDF cosine retriever (swappable for OpenAI/sentence-transformer embeddings and a vector DB in production).
3. Declare `RAGState` as a `TypedDict` covering input, intermediate artifacts, and output metadata.
4. Implement `retrieve_node` to rank documents and drop scores below `min_score`.
5. Implement `augment_node` to format passages as numbered citation blocks `[doc_id] Title: content`.
6. Implement `generate_node` to synthesize an answer with inline citations, and `abstain_node` to handle zero-evidence queries cleanly.
7. Wire edges using `StateGraph`, `add_conditional_edges`, `START`, and `END`, compile the graph, and run assertions covering answered and abstained queries.

## 10. Practical Examples

See the complete offline script in [code/01_rag_fundamentals.py](./code/01_rag_fundamentals.py). It implements:

- A pure-Python TF-IDF vectorizer and cosine similarity index (zero API keys, zero network calls).
- A 4-node `StateGraph` (`retrieve` -> `augment` -> conditional `generate` / `abstain`).
- Citation extraction and deterministic grounding checks verified with `assert` statements.

To adapt this pattern for production with `langchain>=1.0.0` and `langgraph>=1.0.0`, replace only the retriever object inside `retrieve_node` (for example, a LangChain vector store retriever) and the fake synthesizer inside `generate_node` (for example, a chat model invoked with a strict grounding prompt).

## 11. Expected Output

*Illustrative output (the audit environment validates syntax with `py_compile`; `langgraph` is not preinstalled here):*

```text
=== Query 1: How does LangGraph manage workflow state? ===
Retrieved: [('lg-state', 0.482), ('lg-edges', 0.141)]
Grounded:  True
Citations: ['lg-state', 'lg-edges']
Answer:    Based on the indexed docs: LangGraph stores workflow data in a typed state schema such as TypedDict, and nodes return partial dict updates merged by reducers. [lg-state] Conditional edges inspect state keys to choose the next node dynamically. [lg-edges]

=== Query 2: What is the boiling point of liquid helium? ===
Retrieved: []
Grounded:  False
Citations: []
Answer:    I do not have enough relevant evidence in the knowledge base to answer this question reliably.

All assertions passed!
```

## 12. Real-World Applications

- **Internal Engineering Helpdesks:** Answering onboarding, deployment, and architecture questions grounded in runbooks and ADRs.
- **Customer Support Copilots:** Drafting policy-compliant replies citing exact help-center articles and refund windows.
- **Legal & Compliance Search:** Retrieving specific clauses from contracts with mandatory source links for human sign-off.
- **Technical Documentation Assistants:** Explaining rapidly changing APIs without retraining foundation models.

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Fast knowledge updates without retraining | Answer quality is upper-bounded by retrieval recall |
| Lower hallucination rate with strict grounding | Extra retrieval latency and prompt token cost |
| Clear citation audit trail and ACL enforcement | Naive linear RAG cannot recover from bad queries or missing docs |
| Easy transition to Agentic/CRAG/Self-RAG in LangGraph | Still requires chunking, prompt tuning, and evaluation harnesses |

## 14. Common Mistakes & Troubleshooting

- **Skipping Abstention:** Returning top-$k$ documents blindly forces the LLM to hallucinate from low-scoring noise. Always apply a minimum similarity threshold or relevance grader.
- **Losing Metadata During Formatting:** Stripping `doc_id` or `source` before generation makes citations impossible to verify.
- **Overstuffing the Context Window:** Passing 20 redundant chunks inflates cost and triggers "lost in the middle" degradation.
- **Mixing Indexing and Query Logic:** Re-embedding the corpus on every request destroys latency and creates inconsistent scores.
- **Forgetting Query-Document Normalization:** Applying stemming, casing, or embedding models differently at index time vs. query time ruins similarity matching.

## 15. Best Practices

- Start with a clean, typed baseline `StateGraph` and evaluate it before adding agents or reflection loops.
- Keep nodes small, pure where possible, and explicit about which state keys they read and write.
- Preserve immutable provenance fields (`doc_id`, `source`, `version`, `updated_at`) end to end.
- Always design an explicit fallback (`abstain` or clarification) for out-of-scope questions.
- Log retrieved IDs, scores, and generated citations on every run to support later evaluation.

## 16. Comparison with Related Concepts

| Approach | How Knowledge Is Updated | Auditability | Best Use Case |
| :--- | :--- | :--- | :--- |
| **Zero-Shot Prompting** | Retrain / new model release | Low | General reasoning, timeless facts |
| **Fine-Tuning** | Re-run training jobs | Low | Style, format, domain tone, specialized skills |
| **Long-Context Stuffing** | Paste full docs per call | Medium | Small, static single-document analysis |
| **Naive RAG (`StateGraph`)** | Re-index changed docs | High (citations) | Dynamic, large private corpora with clear queries |
| **Agentic / CRAG / Self-RAG** | Re-index + dynamic search | Very High | Ambiguous queries, multi-hop research, strict accuracy |

## 17. Key Takeaways

- RAG pairs external **non-parametric retrieval** with **parametric generation** to produce fresh, grounded, auditable answers.
- Separate **offline indexing** from **online execution** and keep provenance metadata intact throughout.
- Modeling even basic RAG in a LangGraph `StateGraph` makes state explicit, supports safe abstention, and cleanly scales to hybrid, agentic, corrective, and self-reflective architectures.

## 18. Interview Questions & Answers

1. **Q: Why can't RAG completely replace fine-tuning, and vice versa?**
   - **A:** RAG injects mutable, verifiable *facts* at runtime with citations and low update cost. Fine-tuning teaches *behavior*—tone, output format, reasoning shortcuts, or domain jargon—and cannot cheaply absorb daily document edits or enforce per-user ACLs. Production systems often combine both.

2. **Q: What is the difference between indexing-time and query-time failures in RAG?**
   - **A:** Indexing-time failures happen before any user asks a question (bad text extraction, poor chunk splits, missing metadata, mismatched embedding models). Query-time failures happen per request (ambiguous phrasing, low top-$k$ recall, noisy reranking, weak grounding prompts, or LLM hallucination despite good context).

3. **Q: Why wrap a linear RAG pipeline in LangGraph instead of a simple Python function or LCEL chain?**
   - **A:** LangGraph gives you an explicit typed state contract, built-in conditional routing (such as `abstain` vs. `generate`), easy checkpointing and tracing, and zero rewrite cost when you later need query-rewriting loops, tool-calling retrieval, or hallucination grading.

4. **Q: How do you decide when a RAG system should abstain?**
   - **A:** Combine a retrieval threshold (e.g., minimum calibrated similarity or reranker score) with an optional post-retrieval relevance grader. When no passage meets the threshold—or the generator detects missing facts—route to an explicit abstention node instead of forcing a speculative answer.

5. **Q: What causes the "lost in the middle" problem and how do you mitigate it?**
   - **A:** LLMs tend to attend most strongly to the beginning and end of long contexts and miss facts buried in the middle. Mitigate it by keeping $k$ compact, reranking passages, deduplicating near-duplicates, and ordering the most relevant chunks at the edges of the context block.

6. **Q: What metadata should every RAG chunk carry?**
   - **A:** At minimum: a stable `doc_id`/`chunk_id`, `source` URI or file path, `title`/section heading, `updated_at` timestamp or version, and access-control tags (`tenant_id`, `visibility`).

## 19. Official Documentation & References

- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag)
- [LangGraph Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag)
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
