# Notes — AI Research Assistant

> Module: **15 — Real-World Projects** | Project: **01 — AI Research Assistant**

## 1. Introduction

An **AI Research Assistant** transforms a single complex user question into a structured, verifiable research brief backed by inline citations. Unlike a single-shot prompt or simple linear RAG chain, a real research assistant must fan out across multiple information channels concurrently, normalize noisy and duplicate results, weigh source credibility, synthesize coherent prose, and verify that every major claim maps to retrieved evidence before delivering the final output.

## 2. Problem Statement & Scope

**Problem:** Users ask multi-faceted questions (for example, *"Compare durable execution patterns in stateful AI agents and their production trade-offs"*). A single keyword search misses complementary perspectives across academic papers, technical documentation, and industry reports, while naive concatenation overflows context windows and encourages unsupported hallucinations.

**In Scope:**
- Query decomposition into sub-queries paired with target source channels (`academic`, `docs`, `news`).
- Concurrent fan-out search via LangGraph `Send`.
- Canonical URL/title deduplication and heuristic credibility scoring.
- Citation-grounded Markdown synthesis.
- Bounded grounding verification loop (up to `max_revisions`) that catches uncited claims and forces revision.
- Checkpointed state for auditing and replay.

**Out of Scope (for this offline capstone):**
- Live web crawling, CAPTCHA handling, or PDF OCR extraction.
- Real LLM API billing/token accounting (modeled via deterministic fake generators).
- Multi-tenant billing quotas (covered conceptually under production deployment).

## 3. Why LangGraph Fits

- **Dynamic Fan-Out (`Send`):** The number of sub-queries × source channels is determined at runtime; `Send` spawns parallel worker invocations cleanly without hardcoding N branches.
- **Deterministic Aggregation (Reducers):** `Annotated[list[EvidenceItem], operator.add]` merges parallel worker outputs deterministically without race conditions.
- **Explicit Verification Loops:** Grounding checks naturally form a cycle (`synthesize_report` → `verify_grounding` → `synthesize_report`) guarded by an explicit `revision_count` counter.
- **Node-Level Fault Isolation:** Attaching `RetryPolicy` to `search_source` retries transient network timeouts without restarting the entire research job.
- **Checkpointing:** Persisting intermediate evidence and drafts lets engineers inspect why a claim was rejected or resume after a worker outage.

## 4. Core Concepts & State Schema Design

Two separate `TypedDict` schemas keep worker payloads isolated from the parent graph state:

1. **`ResearchState` (parent graph state):**
   - `query`: original user question (`str`).
   - `sub_queries`: decomposed `{sub_query, source}` tasks (`list[SearchTask]`).
   - `raw_evidence`: **reducer-backed** `Annotated[list[EvidenceItem], operator.add]` collecting parallel `search_source` results.
   - `curated_evidence`: deduplicated, ranked evidence items assigned stable citation IDs (`S1`, `S2`, ...).
   - `draft_report`: current Markdown report string.
   - `verification`: structured grounding score, uncited claim warnings, and `passed: bool`.
   - `revision_count` / `max_revisions`: bounded loop counters.
   - `final_report`: approved output string.
   - `audit_log`: **reducer-backed** `Annotated[list[str], operator.add]` capturing execution milestones.

2. **`SearchWorkerState` (private `Send` payload):**
   - `task`: single `SearchTask` dict (`sub_query`, `source`).
   - Only returns `{"raw_evidence": [...], "audit_log": [...]}` back to `ResearchState`.

**Why separate schemas?** Keeping `SearchWorkerState` minimal avoids leaking or accidentally overwriting parent fields like `draft_report` or `revision_count` from concurrent workers.

## 5. How It Works Internally

1. **Superstep 1 (`decompose_query`):** Splits the user query into targeted sub-queries across `academic`, `docs`, and `news`, storing them in `sub_queries`.
2. **Conditional Routing (`dispatch_searches`):** Emits one `Send("search_source", {"task": task})` object per task. LangGraph executes all emitted tasks in parallel within the next superstep.
3. **Superstep 2 (parallel `search_source` workers):** Each worker queries its channel (mock corpus here, external API in prod) and returns a partial state update containing `raw_evidence` and `audit_log`. LangGraph applies the `operator.add` reducer to merge all worker lists.
4. **Superstep 3 (`rank_and_dedupe`):** Normalizes URLs, removes duplicates (keeping the highest credibility score), sorts by `(credibility, relevance)`, and assigns sequential citation keys (`S1`, `S2`, ...).
5. **Superstep 4 (`synthesize_report`):** Builds a structured brief. On revision 0 in this capstone's deterministic simulator, it intentionally omits one citation marker to demonstrate the verification loop; on revision ≥ 1 (or when feedback is present), it anchors every finding to `[S#]`.
6. **Superstep 5 (`verify_grounding`):** Checks that (a) every bullet in Key Findings contains a valid `[S#]` citation pointing to an existing curated source and (b) at least `min_citations` distinct sources are cited. Sets `verification["passed"]` and increments `revision_count` if looping.
7. **Conditional Edge (`route_after_verify`):** Routes back to `synthesize_report` when `not passed and revision_count <= max_revisions`; otherwise routes to `finalize_report`.
8. **Superstep 6 (`finalize_report`):** Attaches the grounding summary footer and formatted bibliography into `final_report`.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    START([START]) --> DEC["decompose_query<br/>(Create sub_query x source tasks)"]
    DEC -->|"Send() fan-out"| S1["search_source<br/>(academic)"]
    DEC -->|"Send() fan-out"| S2["search_source<br/>(docs)"]
    DEC -->|"Send() fan-out"| S3["search_source<br/>(news)"]
    S1 -->|"operator.add"| DEDUP["rank_and_dedupe<br/>(Canonical URL + S# IDs)"]
    S2 -->|"operator.add"| DEDUP
    S3 -->|"operator.add"| DEDUP
    DEDUP --> SYN["synthesize_report<br/>(Structured brief + citations)"]
    SYN --> VER["verify_grounding<br/>(Check valid [S#] coverage)"]
    VER -->|"Failed & rev <= max"| SYN
    VER -->|"Passed or rev > max"| FIN["finalize_report<br/>(Brief + Bibliography)"]
    FIN --> END([END])
```

## 7. Important APIs, Classes, Methods, and Parameters

| API | Module | Role in This Project |
| :--- | :--- | :--- |
| `StateGraph(ResearchState)` | `langgraph.graph` | Declares typed state container and reducer semantics |
| `START`, `END` | `langgraph.graph` | Entry and terminal graph sentinels |
| `Send(node, arg)` | `langgraph.types` | Dynamically dispatches one `search_source` call per task |
| `RetryPolicy(max_attempts=...)` | `langgraph.types` | Retries transient failures inside `search_source` workers |
| `InMemorySaver` | `langgraph.checkpoint.memory` | Persists superstep snapshots per `thread_id` for inspection |
| `operator.add` | stdlib `operator` | Append-only reducer merging parallel `raw_evidence` & `audit_log` |
| `add_conditional_edges(src, fn, path_map)` | `StateGraph` | Drives both `Send` fan-out and post-verification branching |

## 8. Syntax & Code Explanations

**Dynamic Fan-Out with `Send`:**
```python
def dispatch_searches(state: ResearchState) -> list[Send]:
    return [Send("search_source", {"task": task}) for task in state["sub_queries"]]
```
When `dispatch_searches` returns a list of `Send` objects, LangGraph invokes `search_source` once per entry concurrently. Note: if the list could ever be empty, explicitly return `"rank_and_dedupe"` so the graph does not stall or skip aggregation unexpectedly.

**Safe Parallel Reducer:**
```python
raw_evidence: Annotated[list[EvidenceItem], operator.add]
```
Without `operator.add`, LangGraph raises `InvalidUpdateError` when two parallel `search_source` nodes return updates for the same non-reduced key in one superstep.

**Retry Policy Attachment:**
```python
builder.add_node(
    "search_source",
    search_source,
    retry_policy=RetryPolicy(max_attempts=3, initial_interval=0.5),
)
```
In LangGraph `>=1.0.0`, the parameter is `retry_policy` (note: check installed version docs if migrating older code that used `retry`).

## 9. Step-by-Step Implementation

1. Define `SearchTask`, `EvidenceItem`, `VerificationResult`, `ResearchState`, and `SearchWorkerState`.
2. Build a deterministic mock corpus partitioned by source channel (`academic`, `docs`, `news`) with realistic URLs, snippets, and duplicate entries to verify deduplication.
3. Implement `decompose_query` to generate channel-specific tasks from the input query.
4. Implement `search_source` as a pure worker accepting `SearchWorkerState` and returning `{"raw_evidence": [...], "audit_log": [...]}`.
5. Implement `rank_and_dedupe` to canonicalize URLs, resolve duplicates by highest credibility, sort, and assign `[S1]`, `[S2]`, ... labels.
6. Implement `synthesize_report` to generate a Markdown report incorporating revision feedback when present.
7. Implement `verify_grounding` using regex citation extraction and source-ID membership checks.
8. Wire the graph, compile with `InMemorySaver()`, invoke with `thread_id`, and assert deduplication, retry loop recovery, and citation validity.

## 10. Practical Architecture Code (`langgraph>=1.0.0`)

See the complete runnable implementation in [code/01_ai_research_assistant.py](./code/01_ai_research_assistant.py). Key highlights:
- Zero API keys or external network calls.
- Demonstrates an intentional duplicate source URL being collapsed during `rank_and_dedupe`.
- Demonstrates `verify_grounding` catching an uncited bullet on draft 1 and approving draft 2 after revision.
- Verifies checkpoint history length and final bibliography integrity via `assert`.

## 11. Expected Output

> **Note:** `langgraph` is not preinstalled in this audit environment; the output below is **illustrative** of running `code/01_ai_research_assistant.py` with `langgraph>=1.0.0`.

```text
=== AI Research Assistant Report ===
# Research Brief: Compare durable execution patterns in stateful AI agents

## Key Findings
- Durable execution relies on step-level checkpointing so workflows resume from the last committed superstep after crashes [S1].
- Explicit typed state schemas and append reducers eliminate race conditions during parallel fan-out search [S2].
- Bounded evaluation loops with deterministic grounding checks reduce uncited claims before delivery [S3].

## Verification Status
- Passed: True | Score: 1.00 | Revisions: 1 | Distinct Citations: 3

## Sources
- [S1] (academic, credibility=0.95) Durable Execution for Agentic Workflows — https://arxiv.example.org/durable-agents
- [S2] (docs, credibility=0.92) LangGraph Graph API & Persistence Guide — https://docs.langchain.example/langgraph-persistence
- [S3] (news, credibility=0.78) Production Reliability Patterns for AI Research Systems — https://engineering.example.com/ai-reliability

All assertions passed.
```

## 12. Real-World Production Deployment Considerations

- **Persistent Checkpointer:** Replace `InMemorySaver` with `PostgresSaver` (`langgraph-checkpoint-postgres`) for crash recovery across worker replicas.
- **Rate Limits & Concurrency:** Cap parallel `Send` branches (e.g., max 6–10 tasks) or wrap search clients with token-bucket semaphores to avoid HTTP 429 storms.
- **Source Content Sanitization:** Treat retrieved web snippets as untrusted input—strip HTML/script tags and defend against indirect prompt injection before passing text to the synthesizer LLM.
- **Observability:** Trace every superstep, search latency, token count, and grounding score in LangSmith with `thread_id` and `query_hash` metadata tags.
- **Streaming UX:** Stream intermediate `audit_log` events (`"Searching academic..."`, `"Drafting..."`, `"Verifying citations..."`) via `graph.stream(..., stream_mode="updates")`.
- **Caching:** Attach `CachePolicy` or Redis-backed search caching for identical normalized sub-queries within a TTL window.

## 13. Advantages & Limitations

**Advantages:**
- Clean separation of parallel retrieval, deterministic deduplication, synthesis, and verification.
- Auditable citations make it easy for human reviewers to fact-check outputs.
- Bounded revision loop guarantees termination even when evidence quality is mixed.

**Limitations:**
- Regex citation checks confirm *citation presence and valid IDs*, not *semantic entailment*; production systems need an NLI model or LLM-as-a-judge verifier.
- Static heuristic credibility weights can bias against niche authoritative blogs or newly published preprints.
- Map-reduce latency is bounded by the slowest parallel worker unless per-worker timeouts are enforced.

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Missing `operator.add` reducer on `raw_evidence` | `InvalidUpdateError` on parallel superstep | Annotate with `Annotated[list[EvidenceItem], operator.add]` |
| Returning `Send` objects to an empty list | Graph finishes without hitting `rank_and_dedupe` | Return `"rank_and_dedupe"` fallback when `sub_queries` is empty |
| Unbounded verification cycle | `GraphRecursionError` | Enforce `revision_count <= max_revisions` in the router |
| Duplicate URLs differing only in `?utm=...` or trailing `/` | Inflated citation count | Canonicalize scheme, host, path, and strip tracking query params |
| Hallucinated citation IDs like `[S99]` | Broken bibliography links | Validate every extracted ID against `{item["id"] for item in curated_evidence}` |

## 15. Best Practices

- Keep `SearchWorkerState` minimal and isolated from parent graph state.
- Assign citation IDs (`S1`, `S2`, ...) *after* deduplication so IDs are dense, deterministic, and stable across revisions.
- Always surface verification status (`passed`, `score`, `warnings`, `revisions`) in the final artifact when a draft hits `max_revisions` with partial grounding.
- Save raw snippets alongside curated evidence in state/artifacts so LangSmith evaluators can score faithfulness offline.

## 16. Comparison with Alternative Designs

| Dimension | Single-Shot RAG | Linear Chain | This LangGraph Design |
| :--- | :--- | :--- | :--- |
| Multi-source coverage | Low (1 query) | Fixed sequence | Dynamic `Send` fan-out |
| Deduplication & ranking | Basic top-k | Usually ad hoc | Explicit dedicated node |
| Citation verification | None | None | Bounded verify-and-revise cycle |
| Fault tolerance | Whole call fails | Whole chain fails | Per-worker `RetryPolicy` + checkpoints |
| Latency / Cost | Lowest | Medium | Higher (parallelized to stay interactive) |

## 17. Key Takeaways

- Use `Send` for runtime-determined parallel retrieval and `operator.add` to merge worker outputs safely.
- Treat citation verification as a first-class graph loop, never an afterthought in a prompt.
- Deduplicate and assign canonical IDs before synthesis so citation validation becomes a deterministic check.
- Always bound self-correction loops and surface degraded confidence honestly.

## 18. Interview Questions & Answers

**Q1. Why does `raw_evidence` require a reducer like `operator.add` when using `Send`, whereas `curated_evidence` does not?**
Because multiple `search_source` nodes run concurrently in the same superstep and all return updates to `raw_evidence`; without a reducer, LangGraph treats concurrent writes to a single key as a conflict (`InvalidUpdateError`). `curated_evidence` is written by a single node (`rank_and_dedupe`) after the fan-in barrier, so last-write-wins replacement is safe and avoids duplicating deduplicated lists on reruns.

**Q2. What happens if one of five parallel `search_source` workers experiences a transient 503 error?**
With a `RetryPolicy` attached to `search_source`, only that failing worker retries with backoff. In production, if retries are exhausted, you should catch permanent errors inside the worker and return a structured error log item so the other four successful sources still feed `rank_and_dedupe` (graceful degradation).

**Q3. How would you upgrade the regex grounding verifier for semantic faithfulness in production?**
Keep the fast deterministic checks (citation ID validity, uncited bullet detection, minimum distinct sources) as Stage 1. Add Stage 2: an LLM-as-a-judge or small NLI entailment model checking each `(claim_sentence, cited_snippet)` pair, returning structured `{supported, reason, suggested_fix}` feedback for the revision loop.

**Q4. Why might a research assistant still fall victim to indirect prompt injection, and how do you mitigate it?**
Retrieved web pages or PDFs may embed adversarial instructions. Mitigate by wrapping snippets in explicit data delimiters, stripping hidden HTML/instructions, disabling side-effecting tools during synthesis, and enforcing strict output schema validation.

**Q5. How do you control latency and token cost when research queries vary wildly in breadth?**
Cap `sub_queries` (e.g., max 6 tasks), enforce per-worker HTTP timeouts, truncate snippets to a token budget before synthesis, deduplicate early, and route simple factual lookups to a fast single-hop path while reserving the full fan-out graph for multi-faceted queries.

**Q6. Why use `InMemorySaver` only for local dev/tests and what replaces it in production?**
`InMemorySaver` loses all checkpoints on process restart and cannot share thread state across stateless API pods. Production deployments swap in `PostgresSaver` (with connection pooling and retention policies) so runs survive restarts and remain inspectable across replicas.

## 19. Official Documentation & References

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Workflows and Agents (Orchestrator–Worker & Evaluator–Optimizer)](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [Use the Graph API (`Send`, Reducers, `RetryPolicy`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Persistence & Checkpointers](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
