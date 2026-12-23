# Notes — Agentic RAG Chatbot

> Module: **15 — Real-World Projects** | Project: **04 — Agentic RAG Chatbot**

## 1. Introduction

Standard ("naive") RAG follows a rigid `Retrieve → Generate` path: if the retriever returns irrelevant chunks, the LLM hallucinates or confidently cites the wrong policy; if the user says *"thanks!"*, it wastes a vector search call. **Agentic RAG** replaces that blind pipeline with closed-loop reasoning combining **Corrective RAG (CRAG)** (grade documents, rewrite queries, or fall back to web search) and **Self-RAG** (verify generated answers for faithfulness and usefulness before replying).

## 2. Problem Statement & Scope

**Problem:** Answer technical documentation questions accurately over a curated internal knowledge base while handling (a) conversational chitchat without unnecessary retrieval, (b) poorly phrased queries that miss exact terms, (c) out-of-domain questions missing from the internal KB, and (d) drafts containing unsupported claims.

**In Scope:**
- Query triage (`direct_chat` vs. `retrieve`).
- Hybrid mock retriever (lexical token overlap + synonym/concept expansion).
- Per-document relevance grader partitioning hits into `relevant_docs` and discarded chunks.
- Bounded query rewrite loop (`rewrite_count <= max_rewrites`).
- Mock external web fallback when internal docs still fail after rewrites.
- Answer generator with inline `[DOC-#]` / `[WEB-#]` provenance.
- Groundedness + answer-relevance reflection gate (`generation_attempts <= max_gen_attempts`).

**Out of Scope (offline capstone):**
- Dense embedding models, cross-encoder rerankers, and live web search APIs (covered under production considerations).

## 3. Why LangGraph Fits

- **Two Distinct Self-Correction Cycles:** Query-refinement loops (before generation) and faithfulness loops (after generation) are impossible in linear chains without brittle nested `while` logic.
- **Explicit State Separation:** Keeping `raw_docs`, `relevant_docs`, `active_query`, `rewrite_count`, and `grounded` in typed state makes every decision inspectable in LangSmith traces.
- **Thread Persistence:** `InMemorySaver` (or Postgres) preserves conversation history across turns via `thread_id`.

## 4. Core Concepts & State Schema Design

- `original_query`: unmodified user question (always used for answer-relevance checking!).
- `active_query`: rewritten query passed to the retriever.
- `chat_history`: list of `{role, content}` turn records persisted across turns (or `add_messages` in LLM chat apps).
- `route`: `"direct_chat" | "retrieve"`.
- `raw_docs` / `relevant_docs`: lists of `{id, title, text, source_type, score}`.
- `used_web_fallback`: `bool` signaling transparent attribution when web data is used.
- `rewrite_count` / `max_rewrites`: query rewrite budget (default `1`).
- `draft_answer`: candidate response with inline `[DOC-#]` / `[WEB-#]` tags.
- `grounded` / `useful` / `reflection_note`: Self-RAG verification signals.
- `generation_attempts` / `max_gen_attempts`: generation retry budget (default `2`).
- `final_answer`: verified user-facing output.
- `trace`: `Annotated[list[str], operator.add]` concise decision log.

**Important subtlety:** Always compare `useful` against `original_query`, not `active_query`, so query rewriting never drifts off what the user actually asked.

## 5. How It Works Internally

1. **`triage_query`:** Routes greetings/acknowledgements straight to `direct_reply` (zero retrieval latency); routes technical/factual queries to `retrieve_docs`.
2. **`retrieve_docs`:** Queries the mock internal KB using `active_query` (lexical + simple concept match) and assigns relevance scores.
3. **`grade_documents`:** Filters out chunks below the relevance threshold (`>= 0.40`).
   - If `len(relevant_docs) >= 1` → `Command(goto="generate_answer")`.
   - Else if `rewrite_count < max_rewrites` → `Command(goto="rewrite_query")`.
   - Else → `Command(goto="web_fallback")`.
4. **`rewrite_query`:** Expands informal wording using domain synonyms (e.g., `"pause"` → `"interrupt human-in-the-loop"`, `"ok"` → `"approval"`), increments `rewrite_count`, and loops back to `retrieve_docs`.
5. **`web_fallback`:** Queries a mock external docs index and appends `[WEB-#]` items with `used_web_fallback=True`.
6. **`generate_answer`:** Synthesizes an answer citing `[DOC-#]` or `[WEB-#]`. On attempt 1 of a specific test flag (`simulate_hallucination`), it injects an uncited claim to demonstrate the Self-RAG reflection catch.
7. **`verify_answer`:** Checks (a) groundedness (every content sentence has a valid citation ID present in `relevant_docs`) and (b) usefulness (answer shares keywords with `original_query` or acknowledges insufficient context).
   - Passed → `Command(goto="finalize")`.
   - Failed and `generation_attempts < max_gen_attempts` → `Command(goto="generate_answer")`.
   - Exhausted → `Command(goto="finalize")` with an explicit low-confidence disclaimer.
8. **`finalize`:** Appends source citations and updates `chat_history`.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    START([START]) --> TRI["triage_query<br/>(direct_chat vs retrieve)"]
    TRI -->|greeting| DIR["direct_reply"]
    TRI -->|question| RET["retrieve_docs<br/>(Hybrid KB search)"]
    RET --> GRD["grade_documents<br/>(Threshold >= 0.40)"]
    GRD -->|"relevant >= 1"| GEN["generate_answer<br/>(Cited draft)"]
    GRD -->|"weak & rewrites left"| RW["rewrite_query<br/>(Expand terms)"]
    RW --> RET
    GRD -->|"weak & budget spent"| WEB["web_fallback<br/>(Mock web index)"]
    WEB --> GEN
    GEN --> VER["verify_answer<br/>(Grounded + Useful?)"]
    VER -->|"Fail & attempts left"| GEN
    VER -->|"Pass or budget spent"| FIN["finalize<br/>(Append sources)"]
    DIR --> END([END])
    FIN --> END
```

## 7. Important APIs, Classes, Methods, and Parameters

| API | Module | Role in This Project |
| :--- | :--- | :--- |
| `StateGraph(RagState)` | `langgraph.graph` | Defines typed CRAG + Self-RAG state |
| `Command(goto=..., update=...)` | `langgraph.types` | Clean branching inside `triage_query`, `grade_documents`, `verify_answer` |
| `InMemorySaver` | `langgraph.checkpoint.memory` | Multi-turn checkpointing keyed by `thread_id` |
| `operator.add` | stdlib `operator` | Append-only `trace` decision log |

## 8. Syntax & Code Explanations

**CRAG Grading Router:**
```python
if relevant:
    return Command(goto="generate_answer", update={"relevant_docs": relevant, ...})
if state["rewrite_count"] < state["max_rewrites"]:
    return Command(goto="rewrite_query", update={"relevant_docs": [], ...})
return Command(goto="web_fallback", update={"relevant_docs": [], ...})
```
Notice how both loop branches terminate deterministically: `rewrite_query` increments `rewrite_count`, guaranteeing eventual progression to either `generate_answer` or `web_fallback`.

## 9. Step-by-Step Implementation

1. Define `DocChunk` and `RagState` TypedDicts.
2. Create `INTERNAL_KB`, `WEB_INDEX`, and `SYNONYM_MAP` for deterministic offline hybrid retrieval.
3. Implement `triage_query` and `direct_reply`.
4. Implement `retrieve_docs`, `grade_documents`, `rewrite_query`, and `web_fallback`.
5. Implement `generate_answer`, `verify_answer` (groundedness + usefulness checks), and `finalize`.
6. Compile with `InMemorySaver()` and test 4 scenarios: greeting shortcut, query rewrite success, web fallback, and hallucination retry recovery.

## 10. Practical Architecture Code (`langgraph>=1.0.0`)

See [code/01_agentic_rag_chatbot.py](./code/01_agentic_rag_chatbot.py). It exercises all four paths offline with full assertions covering triage, CRAG rewrite, web fallback provenance, and Self-RAG hallucination detection + retry.

## 11. Expected Output

> **Note:** `langgraph` is not preinstalled in this audit environment; output below is **illustrative** of running `code/01_agentic_rag_chatbot.py` with `langgraph>=1.0.0`.

```text
[S1 Greeting] route=direct_chat | trace_len=2
[S2 Rewrite] rewrites=1 web=False grounded=True | citations=['DOC-2']
[S3 Web Fallback] rewrites=1 web=True grounded=True | citations=['WEB-1']
[S4 Hallucination Recovery] attempts=2 grounded=True | citations=['DOC-1']
All assertions passed.
```

## 12. Real-World Production Deployment Considerations

- **Hybrid Retrieval + Reranking:** Pair BM25 (keyword/exact IDs) with dense vector search via Reciprocal Rank Fusion (RRF), then apply a cross-encoder reranker (top 20 → top 5) before grading.
- **Latency Budgets:** Every extra LLM grade/rewrite/verify hop adds latency. Use small fast models (or batch grading in one structured call) and skip `verify_answer` for low-risk FAQ tiers if p95 SLA is tight.
- **ACL / Document Permissions:** Filter vector/BM25 retrieval strictly by `user_roles` / `tenant_id` *inside the retriever query*, never after retrieval.
- **Evaluation Metrics:** Track RAGAS/LangSmith metrics: **Context Recall**, **Context Precision**, **Faithfulness (Groundedness)**, and **Answer Relevance** across a golden QA dataset.
- **Prompt Injection Defense:** Delimit retrieved chunks as untrusted data and strip instruction-like markup from web fallback snippets.

## 13. Advantages & Limitations

**Advantages:**
- Dramatically reduces unsupported hallucinations compared to single-shot RAG.
- Gracefully recovers from poor user phrasing via query rewriting.
- Saves cost and latency on conversational turns via triage.

**Limitations:**
- Higher worst-case latency (multiple retrieval + verification passes).
- Poorly calibrated relevance thresholds cause either over-rewriting (slow) or noisy contexts (inaccurate).
- Mock lexical/synonym grading does not capture subtle negation or temporal staleness.

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Evaluating usefulness against `active_query` instead of `original_query` | Query drift passes unnoticed | Always score answer relevance against `original_query` |
| Carrying over `relevant_docs` from a prior chat turn | Stale citations leak into new answer | Explicitly reset per-turn RAG fields on every new query |
| No max cap on `rewrite_query` or `generate_answer` | Infinite loop on unanswerable questions | Enforce strict `max_rewrites` and `max_gen_attempts` |
| Failing to enforce document ACLs pre-retrieval | Cross-tenant data leakage | Pass `tenant_id` / ACL filters in `context_schema` to the retriever |
| Hiding fallback status from the user | Misleading confidence on web answers | Badge `[WEB-#]` sources clearly and set `used_web_fallback=True` |

## 15. Best Practices

- Return a transparent *"I don't have enough verified information"* disclaimer if both internal KB and web fallback yield no relevant docs.
- Version your chunking strategy, embedding model, and grading rubric together.
- Log `rewrite_count`, `used_web_fallback`, and `grounded` to dashboards to discover missing internal docs (high fallback rate = content gap!).

## 16. Comparison with Alternative Designs

| Dimension | Naive RAG | HyDE + Single Retrieve | CRAG + Self-RAG (This Project) |
| :--- | :--- | :--- | :--- |
| Handles bad phrasing | Poorly | Moderately | Strong (grade + rewrite loop) |
| Handles missing KB docs | Hallucinates | Often hallucinates | Explicit web fallback / abstention |
| Catches hallucinations | No | No | Yes (bounded reflection loop) |
| Latency / Cost | Lowest | Medium | Medium–High (adaptive by triage) |

## 17. Key Takeaways

- Never trust top-k vector similarity blindly—grade relevance explicitly before generation.
- Keep `original_query` separate from `active_query` so self-reflection never drifts from user intent.
- Monitor web fallback rate as a free product signal identifying gaps in your internal documentation.

## 18. Interview Questions & Answers

**Q1. What distinguishes CRAG from Self-RAG?**
**CRAG (Corrective RAG)** operates primarily *pre-generation* on retrieved documents: it grades retrieval quality, rewrites weak queries, and triggers fallback sources (e.g., web search). **Self-RAG** adds *post-generation* reflection: it evaluates whether the draft answer is grounded in the retrieved chunks and actually answers the user's question, triggering regeneration if unsupported.

**Q2. Why should document-level access control happen inside the retriever query instead of in `grade_documents`?**
Filtering inside `grade_documents` wastes retrieval slots (you might fetch top-5 restricted docs and discard all 5, leaving zero results even when authorized docs exist) and increases accidental leakage risk into traces/prompts. Pre-filtering via retriever metadata guarantees unauthorized chunks never enter graph state.

**Q3. How do you keep Agentic RAG latency acceptable for interactive chat?**
Start with a fast `triage_query` classifier to bypass retrieval on greetings, grade documents in parallel or in a single batched structured-output call using a fast/small model, cap `max_rewrites=1` and `max_gen_attempts=2`, and stream progress events to the UI.

**Q4. In a multi-turn conversation, what bug happens if you forget to reset per-turn RAG fields?**
Using the same `thread_id` merges new inputs onto checkpointed state. If `relevant_docs`, `rewrite_count`, or `used_web_fallback` aren't reset at turn start, turn 2 immediately skips rewriting, cites turn 1's docs, or hits `max_gen_attempts` prematurely.

**Q5. How do you decide when to abstain rather than force an answer?**
If `grade_documents` finds zero relevant internal chunks *and* `web_fallback` returns zero relevant results (or `verify_answer` still fails groundedness after `max_gen_attempts`), return a grounded abstention stating what was searched and asking for clarification instead of guessing.

**Q6. What offline eval metrics prove Agentic RAG is actually better than Naive RAG?**
Measure **Faithfulness / Groundedness**, **Context Precision & Recall**, **Answer Relevance**, **Abstention Accuracy** on unanswerable questions, and **p95 Latency / Cost per query** across a regression suite comparing both graphs side by side.

## 19. Official Documentation & References

- [Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag)
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [Use the Graph API (`Command`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Persistence & Multi-Turn Threads](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)
