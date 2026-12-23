# Notes — Self-RAG

> Module: **11 — RAG with LangGraph** | Subtopic: **10 — Self-RAG**

## 1. Introduction

CRAG and hybrid retrieval ensure good *inputs* reach the LLM. Yet LLMs can still invent dates, swap numbers, or drift off-topic while drafting an answer from perfectly good passages. **Self-RAG** ([Asai et al., 2023, arXiv:2310.11511](https://arxiv.org/abs/2310.11511)) trains a model to emit reflection tokens (`Retrieve`, `ISREL`, `ISSUP`, `ISUSE`)—and in **LangGraph**, we generalize that exact architecture to *any* LLM by expressing each reflection check as an explicit grader node and conditional edge.

## 2. What Is the Concept

Self-RAG wraps generation inside four sequential **self-reflection critiques**:

1. **`Retrieve` (Need Retrieval?):** Decides whether external evidence is required or the prompt can be answered directly.
2. **`ISREL` (Is Relevant?):** Grades whether each retrieved passage actually relates to the question.
3. **`ISSUP` (Is Supported / Grounded?):** Verifies that every factual claim in the generated draft is entailed by the retrieved passages (hallucination check).
4. **`ISUSE` (Is Useful?):** Verifies that the grounded answer directly and completely resolves the user's question.

If `ISSUP` fails, the graph **regenerates** with stricter grounding (up to `max_gen_retries`). If `ISUSE` fails, the graph can **rewrite the query** and retrieve better evidence (up to `max_rewrites`) or safely abstain.

## 3. Why It Is Important

- **Stops Hallucinations Before Delivery:** Catches fabricated numbers, invented policies, and unsupported claims before they reach the user.
- **Separates Truth From Relevance:** An answer copied verbatim from an irrelevant paragraph is *grounded* (`ISSUP=True`) yet *useless* (`ISUSE=False`)—checking both prevents misleading responses.
- **Works With Off-the-Shelf Models:** LangGraph implements Self-RAG's control loop with standard prompt/structured-output graders—no custom fine-tuning required.
- **Produces Rich Audit Traces:** Recording verdicts at every gate makes post-incident reviews crystal clear.

## 4. Core Concepts & Terminology

- **`Retrieve` Gate:** Adaptive check avoiding unnecessary retrieval on chitchat or timeless trivia.
- **`ISREL` (Relevance Critique):** Filters noisy passages *before* generation.
- **`ISSUP` (Support / Groundedness Critique):** Post-generation NLI/entailment check catching hallucinations (commonly `fully_supported`, `partially_supported`, `no_support`).
- **`ISUSE` (Usefulness Critique):** Post-generation check ensuring the answer addresses the user's actual question.
- **Regeneration Budget (`max_gen_retries`):** Caps how many times a failing draft can be regenerated before safe abstention.
- **Safe Abstention:** Explicit refusal when repeated reflection cycles cannot verify a grounded, useful answer.

## 5. How It Works Internally

1. **`decide_retrieve`:** Routes greetings/direct questions straight to `direct_answer`; otherwise enters `retrieve`.
2. **`grade_relevance` (`ISREL`):** Scores each retrieved doc and drops irrelevant passages. If none survive, rewrites/retries (or abstains).
3. **`generate`:** Produces a draft answer citing `[doc_id]`. On retry attempts (`gen_attempts > 1`), applies strict extractive grounding mode.
4. **`check_supported` (`ISSUP`):** Checks every sentence/token claim in `draft_answer` (including numeric literals!) against the kept documents.
   - If supported -> proceed to `check_useful`.
   - If unsupported & retries left -> loop back to `generate`.
   - If unsupported & budget exhausted -> route to `abstain`.
5. **`check_useful` (`ISUSE`):** Checks whether `draft_answer` covers the core terms/intent of `question`.
   - If useful -> `finalize` -> `END`.
   - If not useful -> `abstain` (or `rewrite_query` in extended graphs) -> `END`.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S((START)) --> DR{"Retrieve?"}
    DR -- "No" --> DIR["direct_answer"]
    DR -- "Yes" --> RT["retrieve"]
    RT --> REL{"ISREL: Docs Relevant?"}
    REL -- "No" --> AB["abstain"]
    REL -- "Yes" --> GEN["generate (draft)"]
    GEN --> SUP{"ISSUP: Grounded?"}
    SUP -- "No (retries left)" --> GEN
    SUP -- "No (exhausted)" --> AB
    SUP -- "Yes" --> USE{"ISUSE: Useful?"}
    USE -- "Yes" --> FIN["finalize"]
    USE -- "No" --> AB
    DIR --> E((END))
    FIN --> E
    AB --> E
```

## 7. Important APIs, Classes, Methods & Parameters

| API / Symbol | Package | Purpose & Key Parameters |
| :--- | :--- | :--- |
| `StateGraph` | `langgraph.graph` | Supports cyclical `generate -> check_supported -> generate` refinement loops. |
| `add_conditional_edges(src, fn, path_map)` | `langgraph.graph` | Wires `Retrieve`, `ISREL`, `ISSUP`, and `ISUSE` decision gates. |
| `Annotated[list[str], operator.add]` | `typing` / `operator` | Accumulates reflection trace events across retries. |
| `with_structured_output` | `BaseChatModel` | Production pattern returning typed verdicts (`supported: bool`, `unsupported_claims: list[str]`, `useful: bool`). |

## 8. Syntax & Code Explanations

```python
def verify_grounded(answer: str, context_text: str) -> tuple[bool, list[str]]:
    # Flag any numeric values in the answer absent from retrieved context.
    ctx_nums = set(re.findall(r"\b\d+\b", context_text))
    ans_nums = set(re.findall(r"\b\d+\b", answer))
    invented_nums = sorted(ans_nums - ctx_nums)
    ...
```

- **Why check numbers explicitly?** LLMs frequently invent plausible-sounding numbers (`"30 days"` instead of `"90 days"`). Checking numeric fidelity alongside claim-word overlap catches a major class of production hallucinations instantaneously.

## 9. Step-by-Step Implementation

1. Define a grounded corpus with factual numbers and details (e.g., `"90 days"` key rotation, `"24 hours"` audit SLA).
2. Implement `decide_retrieve`, `retrieve`, and `grade_relevance` (`ISREL`).
3. Implement `generate_node` supporting a `simulate_hallucination` test flag on attempt #1 (inserting an unsupported claim like `"365 days"` and `"blockchain ledger"`), then generating strictly from docs on attempt #2.
4. Implement `check_supported_node` (`ISSUP`) checking both numeric literals and content-word entailment against the context.
5. Implement `check_useful_node` (`ISUSE`) verifying the answer addresses the user's question terms.
6. Compile the `StateGraph` and run assertions covering: clean grounded pass, hallucination caught & repaired on retry, and permanently hallucinated draft safely abstaining after exhausting `max_gen_retries`.

## 10. Practical Examples

See [code/01_self_rag.py](./code/01_self_rag.py). It runs completely offline with zero API keys and exercises all reflection paths—including catching a fabricated number (`365` vs `90`) on draft #1, retrying into strict extractive mode, and passing both `ISSUP` and `ISUSE`.

In production, implement `ISREL`, `ISSUP`, and `ISUSE` with fast structured-output judge calls (or dedicated NLI/entailment cross-encoders for `ISSUP` to cut latency and self-preference bias).

## 11. Expected Output

*Illustrative output (the audit environment validates syntax with `py_compile`; `langgraph` is not preinstalled here):*

```text
[clean]     status=accepted | attempts=1 | trace=['decide_retrieve', 'retrieve', 'grade_relevance', 'generate', 'check_supported', 'check_useful', 'finalize']
[repaired]  status=accepted | attempts=2 | trace=['decide_retrieve', 'retrieve', 'grade_relevance', 'generate', 'check_supported', 'generate', 'check_supported', 'check_useful', 'finalize']
[abstained] status=abstained | attempts=2 | trace=['decide_retrieve', 'retrieve', 'grade_relevance', 'generate', 'check_supported', 'generate', 'check_supported', 'abstain']

All assertions passed!
```

## 12. Real-World Applications

- **Healthcare & Clinical Decision Support:** Mandatory groundedness verification before presenting dosing or protocol guidance.
- **Financial & Legal Advisory:** Preventing fabricated figures, dates, or regulatory deadlines.
- **Customer-Facing Policy Bots:** Ensuring refund windows and SLAs match retrieved policy text verbatim.
- **High-Stakes Internal Runbooks:** Catching hallucinated CLI flags or config keys before engineers run them in production.

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Strong defense against post-retrieval hallucinations | Higher latency & token cost (extra critique + retry calls) |
| Clearly separates `grounded` from `useful` | Same-model judges can exhibit self-preference bias |
| Explicit audit trail of every critique verdict | Over-strict `ISSUP` graders reject valid paraphrases |
| Easy to upgrade incrementally over existing RAG graphs | Needs calibrated rubrics and retry caps |

## 14. Common Mistakes & Troubleshooting

- **Checking Only `ISSUP` and Skipping `ISUSE`:** Lets the system answer `"Yes, I found a document about parking."`—100% grounded, 0% useful.
- **No `max_gen_retries` Cap:** A stubbornly failing hallucination check loops forever until `GraphRecursionError`.
- **Self-Grading With Weak Prompts:** Asking *"Is this good?"* produces sycophantic `True` verdicts. Decompose into atomic checks (numbers, entities, claims) with strict rubrics and ideally a different/smaller judge or NLI model.
- **Returning Drafts Silently on Exhausted Retries:** When `max_gen_retries` runs out, always abstain or display a warning—never return the rejected hallucinated draft!

## 15. Best Practices

- Bound regeneration retries tightly (`max_gen_retries=1` or `2`).
- Use deterministic checks (citation ID validity, exact number matching) *before* spending tokens on an LLM groundedness judge.
- On retry after `ISSUP` failure, pass the exact `unsupported_claims` feedback back into `generate` and lower temperature.
- Track `first_pass_grounded_rate`, `repair_rate`, and `abstention_rate` to monitor prompt and corpus health.

## 16. Comparison with Related Concepts

| Concept | Paper / Pattern | Distinguishing Mechanism |
| :--- | :--- | :--- |
| **Agentic RAG** | Tool-use loop | Decides *whether* to call retrieval and rewrites poor queries |
| **Adaptive RAG** | Query complexity router | Picks the *source/strategy* before retrieval |
| **Corrective RAG (CRAG)** | `arXiv:2401.15884` | Pre-generation triage + strip refinement + web fallback |
| **Self-RAG** | `arXiv:2310.11511` | **Pre- and post-generation reflection (`Retrieve`, `ISREL`, `ISSUP`, `ISUSE`)** |

## 17. Key Takeaways

- Self-RAG protects against **generation-phase hallucinations** even when retrieval succeeds.
- Checking both **`ISSUP` (grounded)** and **`ISUSE` (useful)** prevents both fabricated answers and irrelevant refusals.
- Always pair reflection loops with deterministic claim checks, bounded retries, and safe abstention.

## 18. Interview Questions & Answers

1. **Q: What are the four reflection signals in Self-RAG (`arXiv:2310.11511`)?**
   - **A:** `Retrieve` (is external retrieval needed?), `ISREL` (is each retrieved passage relevant?), `ISSUP` (is the generated answer supported by the passage?), and `ISUSE` (is the answer useful for resolving the user's question?).

2. **Q: Give an example of an answer that passes `ISSUP` (grounded) but fails `ISUSE` (useful).**
   - **A:** User asks *"What is the API key rotation period?"* and the bot replies *"API keys are used to authenticate requests."* That sentence may be verbatim in the doc (100% grounded), yet it never answers the rotation period (0% useful).

3. **Q: Why is there a risk of "self-preference bias" in Self-RAG?**
   - **A:** When the exact same LLM both drafts and grades its own output, it tends to favor its own phrasing and overlook subtle logical leaps. Mitigate this by pairing deterministic checks (exact numbers/citations) with a separate judge model or specialized NLI entailment checker.

4. **Q: How is the LangGraph implementation of Self-RAG different from the original paper's training approach?**
   - **A:** The original paper fine-tuned a single LLM to emit special reflection tokens inline during decoding. LangGraph implements the same critique-and-branch semantics at the orchestration layer using any off-the-shelf model and explicit `StateGraph` grader nodes—no fine-tuning needed.

5. **Q: What should happen when `check_supported` fails on the final allowed retry?**
   - **A:** Never return the unverified draft as a normal answer. Route to an `abstain` node (or return an explicitly flagged uncertainty message with links to the raw retrieved passages for human verification).

## 19. Official Documentation & References

- [Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection (arXiv:2310.11511)](https://arxiv.org/abs/2310.11511)
- [LangGraph Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag)
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
