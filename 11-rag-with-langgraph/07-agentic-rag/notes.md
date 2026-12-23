# Notes — Agentic RAG

> Module: **11 — RAG with LangGraph** | Subtopic: **07 — Agentic RAG**

## 1. Introduction

Traditional RAG forces every user message—even *"hi, what can you do?"* or *"summarize what we just wrote"*—through the vector database, wasting latency and injecting irrelevant snippets. Worse, when a vague question (*"how do retries work here?"*) pulls poor chunks, linear RAG blindly generates a weak answer. **Agentic RAG** puts an explicit decision loop around retrieval so the system decides *if*, *when*, and *how* to search.

## 2. What Is the Concept

In **Agentic RAG**, retrieval is modeled as an **optional, repeatable action** inside a stateful LangGraph loop:

1. **`agent_decide`:** Decides whether the query needs external lookup (`retrieve`) or can be answered directly (`direct_answer`).
2. **`retrieve`:** Calls the retrieval tool using the current query (or rewritten query).
3. **`grade_docs`:** Evaluates whether the retrieved passages are actually relevant to the question.
4. **`rewrite_query`:** If passages are irrelevant and budget remains, reformulates the query to improve vocabulary alignment and loops back to `retrieve`.
5. **`generate` / `abstain`:** Synthesizes a grounded answer from relevant docs or safely abstains once the retry budget is exhausted.

## 3. Why It Is Important

- **Saves Unnecessary Retrieval:** Greetings, math, and conversational follow-ups skip database lookups cleanly.
- **Recovers From Poor Phrasing:** Terse or jargon-mismatched queries get rewritten and retried automatically.
- **Supports Multi-Tool Search:** An agent can choose among multiple retrievers (docs, API specs, changelog, tickets).
- **Predictable Control & Auditability:** Explicit `rewrite_count` and `trace` fields eliminate runaway cost loops.

## 4. Core Concepts & Terminology

- **Retrieve-or-Respond Gate:** Conditional node deciding whether external context is required.
- **Retrieval Tool:** A clean callable (or `@tool`-decorated function in LangChain) returning structured passages with metadata.
- **Document Relevance Grader:** Structured check returning binary (`yes`/`no`) or continuous relevance verdicts on retrieved docs.
- **Query Rewriter:** Rewrites ambiguous, pronoun-heavy, or synonym-mismatched user queries into sharper search queries.
- **Rewrite Budget (`max_rewrites`):** Explicit cap guaranteeing termination even when no relevant documents exist.
- **Recursion Limit:** LangGraph's built-in runtime safeguard (`config={"recursion_limit": 25}`) catching accidental infinite cycles.

## 5. How It Works Internally

During execution of the `StateGraph`:

1. `agent_decide` inspects `question` and chooses `"retrieve"` or `"direct"`.
2. `"retrieve"` executes the retriever against `active_query` (initialized to `question`) and records retrieved docs.
3. `grade_docs` scores lexical/semantic relevance of each doc against `question` and marks `docs_relevant: bool`.
4. `route_after_grade` sends execution to:
   - `"generate"` when `docs_relevant` is `True`.
   - `"rewrite_query"` when `docs_relevant` is `False` and `rewrite_count < max_rewrites`.
   - `"abstain"` when `docs_relevant` is `False` and `rewrite_count >= max_rewrites`.
5. `rewrite_query` increments `rewrite_count`, updates `active_query`, and loops unconditionally back to `retrieve`.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S((START)) --> D["agent_decide"]
    D -- "direct" --> DIR["direct_answer"]
    D -- "retrieve" --> RT["retrieve (tool)"]
    RT --> GR{"grade_docs: Relevant?"}
    GR -- "Yes" --> GEN["generate"]
    GR -- "No + budget left" --> RW["rewrite_query"]
    RW --> RT
    GR -- "No + budget exhausted" --> AB["abstain"]
    DIR --> E((END))
    GEN --> E
    AB --> E
```

## 7. Important APIs, Classes, Methods & Parameters

| API / Symbol | Package | Purpose & Key Parameters |
| :--- | :--- | :--- |
| `StateGraph` | `langgraph.graph` | Supports cyclical edges (`rewrite_query -> retrieve`) with bounded termination. |
| `add_conditional_edges(src, fn, path_map)` | `langgraph.graph` | Implements retrieve-or-respond and post-grade branching. |
| `Annotated[list[str], operator.add]` | `typing` / `operator` | Accumulates execution `trace` steps across loop iterations without overwriting prior entries. |
| `ToolNode` / `tools_condition` | `langgraph.prebuilt` | Current helpers for dispatching `@tool` calls from `AIMessage.tool_calls` inside a `StateGraph`. |
| `langchain.agents.create_agent` | `langchain.agents` | High-level `>=1.0.0` alternative when you only need a standard tool-calling ReAct loop (replaces deprecated `langgraph.prebuilt.create_react_agent`). |

## 8. Syntax & Code Explanations

```python
import operator
from typing import Annotated, TypedDict


class AgenticRAGState(TypedDict):
    question: str
    active_query: str
    documents: list[dict[str, object]]
    docs_relevant: bool
    rewrite_count: int
    max_rewrites: int
    answer: str
    citations: list[str]
    trace: Annotated[list[str], operator.add]
```

- **Why use `operator.add` on `trace`?** Each node simply returns `{"trace": ["retrieve"]}` and LangGraph appends it automatically—ideal for debugging multi-turn rewrite cycles.
- **Why keep `question` separate from `active_query`?** Overwriting the original `question` during rewriting corrupts downstream grading and generation against what the user actually asked.

## 9. Step-by-Step Implementation

1. Define a deterministic document corpus and offline TF-IDF/keyword retriever tool.
2. Build `agent_decide` to distinguish conversational/direct prompts from factual KB queries.
3. Build `retrieve_node` searching with `state["active_query"]`.
4. Build `grade_docs_node` filtering out low-overlap docs and setting `docs_relevant`.
5. Build `rewrite_query_node` expanding vague domain shorthand (e.g., `"state stuff"` -> `"langgraph typeddict state reducers"`) and incrementing `rewrite_count`.
6. Wire the cyclical `StateGraph` with `max_rewrites=2` and test three paths: direct answer, immediate hit, and rewrite-then-hit (plus exhausted-budget abstention).

## 10. Practical Examples

See [code/01_agentic_rag.py](./code/01_agentic_rag.py). It runs four representative scenarios offline—direct greeting, immediate hit, rewrite recovery, and safe abstention after exhausting `max_rewrites`—and prints the exact `trace` list for every run.

In production, follow the [LangGraph Agentic RAG tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag): bind a `@tool` retriever to a chat model, grade relevance with structured output (`with_structured_output`), and keep the same `max_rewrites` guard.

## 11. Expected Output

*Illustrative output (the audit environment validates syntax with `py_compile`; `langgraph` is not preinstalled here):*

```text
[direct]   trace=['agent_decide', 'direct_answer'] | citations=[]
[hit]      trace=['agent_decide', 'retrieve', 'grade_docs', 'generate'] | citations=['lg-checkpoint']
[rewrite]  trace=['agent_decide', 'retrieve', 'grade_docs', 'rewrite_query', 'retrieve', 'grade_docs', 'generate'] | citations=['lg-state']
[abstain]  trace=['agent_decide', 'retrieve', 'grade_docs', 'rewrite_query', 'retrieve', 'grade_docs', 'rewrite_query', 'retrieve', 'grade_docs', 'abstain'] | citations=[]

All assertions passed!
```

## 12. Real-World Applications

- **Multi-Source Engineering Assistants:** Deciding whether to query internal docs, GitHub issues, or respond directly.
- **Ambiguous Support Triage:** Reformulating terse user messages (*"billing broke"*) into structured search terms before answering.
- **Multi-Hop Research Agents:** Running iterative retrieval passes until all sub-questions are supported.
- **Compliance Chatbots:** Refusing to guess when even rewritten queries fail to surface approved policy clauses.

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Avoids wasted retrieval on conversational inputs | Adds extra LLM/grader latency on retrieved queries |
| Recovers from vague or vocabulary-mismatched queries | Poorly tuned graders can loop unnecessarily |
| Scales naturally to multiple specialized retrieval tools | Higher token cost than single-shot linear RAG |
| Built-in cycle safety via `max_rewrites` + `recursion_limit` | Harder to debug without step-by-step `trace` logging |

## 14. Common Mistakes & Troubleshooting

- **Missing Retry Caps:** Forgetting `max_rewrites` turns an out-of-scope question into an infinite loop until `GraphRecursionError` crashes the request.
- **Overwriting the Original User Question:** Always grade and synthesize against `state["question"]`, while sending `state["active_query"]` only to the retriever.
- **Using Unstructured Text Graders:** Parsing `"Yes, I think..."` with fragile `.startswith("yes")` fails randomly; use Pydantic structured outputs in production.
- **Broad Tool Descriptions:** When multiple retrieval tools exist, vague docstrings confuse the agent into picking the wrong index.

## 15. Best Practices

- Keep a hard `max_rewrites` (`1–2` is usually optimal for latency vs. recall).
- Record every loop step, active query, and doc score in `trace` / structured logs.
- Use `state["question"]` for grading and generation; only mutate `active_query` during rewrites.
- Always pair rewrite loops with a graceful `abstain` or clarification exit node.

## 16. Comparison with Related Concepts

| Pattern | Core Decision | Loop / Fallback | Best For |
| :--- | :--- | :--- | :--- |
| **Naive RAG** | Always retrieve once | None | Simple, well-phrased FAQ lookup |
| **Agentic RAG** | Retrieve or respond? Rewrite if poor? | Tool loop + query rewrite | General assistants & multi-tool KB search |
| **Adaptive RAG** | Which *route/index* suits this query? | Route selector | Diverse query complexity (direct vs. KB vs. web) |
| **Corrective RAG (CRAG)** | Are docs Correct / Ambiguous / Incorrect? | Web fallback + refinement | High-accuracy search against partial corpora |
| **Self-RAG** | Need retrieval? Grounded? Useful? | Reflection gates | Strict hallucination control |

## 17. Key Takeaways

- Agentic RAG treats retrieval as a **conditional, repeatable tool** rather than a hardcoded first step.
- Separating `question` from `active_query` prevents semantic drift during query rewriting.
- Always enforce explicit termination budgets (`max_rewrites`) and log full `trace` histories.

## 18. Interview Questions & Answers

1. **Q: How does Agentic RAG differ from Naive RAG?**
   - **A:** Naive RAG runs a fixed `retrieve -> generate` chain for every input. Agentic RAG decides *whether* retrieval is needed, inspects whether returned passages are relevant, rewrites weak queries iteratively, and abstains cleanly if evidence never appears.

2. **Q: Why must you preserve both `question` and `active_query` in graph state?**
   - **A:** `active_query` is optimized for search engines (keywords, expanded synonyms). Grading and final synthesis must evaluate against the user's true original `question`, otherwise repeated rewrites drift away from what the user asked.

3. **Q: How do you prevent infinite loops in a LangGraph Agentic RAG workflow?**
   - **A:** Combine an explicit state counter (`rewrite_count < max_rewrites`) in the conditional router with LangGraph's runtime `recursion_limit` safeguard, routing exhausted attempts to an `abstain` or escalation node.

4. **Q: When should you choose `langchain.agents.create_agent` vs. a custom `StateGraph`?**
   - **A:** Use `create_agent` when a standard tool-calling loop with minimal custom control suffices. Build a custom `StateGraph` when you need deterministic guardrails, explicit grading nodes, custom retry counters, parallel fan-out, or exact tracing between stages.

5. **Q: What is the biggest latency bottleneck in Agentic RAG and how can you reduce it?**
   - **A:** Sequential LLM round-trips (decide -> retrieve -> grade -> rewrite -> retrieve -> generate). Reduce latency by using smaller/faster models for routing and grading, capping `max_rewrites` at 1–2, running doc grading in parallel, and skipping `agent_decide` for known KB-only endpoints.

## 19. Official Documentation & References

- [LangGraph Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag)
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
