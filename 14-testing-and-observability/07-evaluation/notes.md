# Notes — Evaluation

> Module: **14 — Testing & Observability** | Lesson: **07 — Evaluation**

## 1. Introduction

Software tests answer a binary question: *"Did the code execute as wired?"* AI **evaluation** answers the harder product question: *"Is the agent actually accurate, helpful, grounded, and choosing the right tools across diverse inputs—and did our latest prompt or model change improve it or silently regress it?"* Without structured evaluation, teams fall into "vibe checking" a handful of prompts before shipping.

## 2. What Is the Concept

Evaluation pairs three core ingredients:
1. **Dataset:** A curated, versioned collection of representative examples (`inputs`, expected routes/trajectories, reference answers, edge cases, and failure examples from production traces).
2. **Target:** The LangGraph workflow or agent function being benchmarked.
3. **Evaluators:** Scoring functions that inspect target outputs (and optionally trajectories/intermediate states) to emit numeric or boolean scores (`EvalScore` / `{key, score, comment}`).

In production workflows, this local pattern maps directly onto **LangSmith datasets, experiments, and `client.evaluate(...)`**.

## 3. Why It Is Important

- **Replaces guesswork with metrics:** Quantify the exact impact of switching models, editing prompts, or changing chunk sizes.
- **Catches silent regressions:** A prompt tweak that improves billing answers might quietly break auth routing; a dataset gate catches it before merge.
- **Balances speed and nuance:** Combine instant deterministic evaluators (exact match, schema, trajectory) with targeted LLM-as-a-Judge rubrics for open-ended quality.
- **Continuous improvement flywheel:** Real production failures flow from LangSmith traces straight into the regression dataset.

## 4. Core Concepts & Terminology

- **Offline Evaluation:** Running a candidate graph version against a golden dataset prior to release (CI/CD or pre-merge).
- **Online Evaluation:** Scoring live sampled production traffic continuously to detect drift or degraded user experience.
- **Evaluation Granularity:**
  - *Single-step:* Scores one node (e.g., router accuracy or retrieval recall@k).
  - *Trajectory:* Scores the sequence of tool calls and graph nodes executed.
  - *Final response:* Scores correctness, tone, groundedness, or required facts in the final answer.
- **LLM-as-a-Judge:** Using a calibrated grader model with an explicit rubric and reference answer to score semantic qualities (faithfulness, helpfulness, conciseness) that regexes cannot measure.
- **Regression gate:** Automated threshold assertion (e.g., `route_accuracy >= 0.98`, `trajectory_exact >= 0.95`) that fails CI if metrics drop.

## 5. How It Works Internally

An evaluation harness executes a disciplined loop:
1. Iterate through every row (`EvalExample`) in the versioned dataset.
2. Execute `target(example.inputs)` cleanly with isolated state (fresh `thread_id` / `InMemorySaver` per row so examples never contaminate each other).
3. Run each evaluator against `(outputs, example)` to produce normalized scores (`0.0` to `1.0` or binary).
4. Aggregate scores per metric key (`mean`, pass rate, p95 latency) and compare against baseline thresholds or a prior experiment run.
5. In LangSmith, `client.evaluate(target, data="support-golden-v1", evaluators=[...])` automates parallel execution, trace linking, side-by-side experiment diffs, and dataset versioning.

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    DS["Versioned Dataset\n(inputs, expected route/tools, facts)"] --> RUN["Evaluation Runner\n(isolated thread_id per example)"]
    RUN --> TGT["Target LangGraph Workflow"]
    TGT --> EV1["Deterministic Evaluator\n(route_accuracy)"]
    TGT --> EV2["Trajectory Evaluator\n(trajectory_exact)"]
    TGT --> EV3["Content / Judge Evaluator\n(keyword_coverage / LLM judge)"]
    EV1 --> AGG["Score Aggregator"]
    EV2 --> AGG
    EV3 --> AGG
    AGG --> GATE{"Meets Threshold Gate?"}
    GATE -- "Yes" --> PASS["Promote / Merge"]
    GATE -- "No" --> FAIL["Block Release and Inspect Diffs"]
```

## 7. Important APIs / Classes / Methods / Parameters

| API / Function | Package | Purpose |
| :--- | :--- | :--- |
| `client.evaluate(target, data=..., evaluators=...)` | `langsmith` | Official SDK entrypoint replacing legacy `run_on_dataset`. |
| `client.create_dataset(...)` / `create_examples(...)` | `langsmith` | Creates and versions datasets from local fixtures or traces. |
| Evaluator signature `(outputs, reference_outputs)` | Custom / LangSmith | Returns `{"key": str, "score": float, "comment": str}`. |
| `LANGSMITH_TRACING` / `LANGSMITH_API_KEY` | Environment vars | Authenticates dataset reads and experiment trace uploads. |
| `LANGSMITH_PROJECT` | Environment var | Separates evaluation experiments from production traffic. |

## 8. Syntax & Code Explanations

```python
def score_trajectory_match(outputs: dict[str, Any], example: EvalExample) -> EvalScore:
    actual = outputs.get("tools_used", [])
    ok = actual == example.expected_tools
    return EvalScore(
        key="trajectory_exact",
        score=1.0 if ok else 0.0,
        comment=f"expected={example.expected_tools}, got={actual}",
    )
```

Returning a structured `comment` alongside `score` makes failures immediately actionable in CI logs and LangSmith experiment tables.

## 9. Step-by-Step Implementation

1. **Seed a starter dataset (20–50 cases):** Include happy paths, ambiguous queries, edge cases, and past production bugs.
2. **Layer cheap deterministic evaluators first:** Exact route match, schema validity, required keywords, and tool trajectory checks.
3. **Add targeted LLM-as-a-Judge checks only where needed:** Use concise binary/1–5 rubrics with reference criteria; validate judge agreement against human labels on ~30 samples.
4. **Isolate each example run:** Use a fresh `InMemorySaver` or unique `thread_id` per row.
5. **Enforce threshold gates in CI:** Start with realistic baseline floors and raise them incrementally as quality improves.
6. **Promote production failures into the dataset:** Every verified incident becomes a new permanent test row.

## 10. Practical Examples

See the complete runnable offline evaluation harness at [code/01_evaluation.py](./code/01_evaluation.py). It includes:
- `EvalExample` dataset rows mirroring LangSmith examples.
- Three evaluators: `score_route_accuracy`, `score_trajectory_match`, and `score_required_keywords`.
- `run_evaluation(...)` aggregating per-metric averages and raising `AssertionError` if any regression threshold fails.

```bash
python 14-testing-and-observability/07-evaluation/code/01_evaluation.py
```

## 11. Expected Output

*Illustrative Output (when executed in an environment with `langgraph>=1.0.0` installed):*

```text
PASS: Evaluation summary = {'route_accuracy': 1.0, 'trajectory_exact': 1.0, 'keyword_coverage': 1.0}
```

## 12. Real-World Applications

- **Model upgrades & cost optimization:** Prove a smaller, faster model maintains >=98% route accuracy and faithfulness before migrating.
- **RAG tuning:** Benchmark embedding models, chunking strategies, and rerankers on retrieval recall + groundedness.
- **Enterprise support copilots:** Run nightly LangSmith evaluations to detect regressions caused by updated policy documents or prompts.

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Objective, repeatable measurement across releases | Curating high-signal datasets requires domain expertise |
| Catches both trajectory and semantic regressions | LLM-as-a-Judge introduces cost, latency, and subtle bias |
| Directly connects production traces to CI gates | Overfitting to a tiny static dataset gives false confidence |

## 14. Common Mistakes & Troubleshooting

- **Relying solely on LLM-as-a-Judge for deterministic rules:** Don't ask an LLM whether JSON is valid or whether `refund` appeared in a list—check deterministically in Python.
- **Ignoring judge biases:** Judges can favor longer answers (*verbosity bias*) or the first option (*position bias*). Mitigate with concise rubrics, reference answers, and order randomization in pairwise comparisons.
- **Stale datasets:** Never treating production bugs as new rows causes evaluations to measure yesterday's problems.
- **Using legacy `run_on_dataset`:** Prefer `client.evaluate(...)` in current LangSmith SDKs.

## 15. Best Practices

- Keep a **fast deterministic eval suite** on every PR and a **larger live + judge suite** on release branches or nightly schedules.
- Track evaluator calibration: spot-check judge scores against human annotations whenever you modify a rubric.
- Version datasets explicitly (`support-golden-v1`, `v2`) so experiment deltas stay apples-to-apples.
- Report *per-slice* metrics (billing vs. auth vs. general), not only a single blended average.

## 16. Comparison with Related Concepts

| Approach | Deterministic? | Measures Semantic Quality? | Cost | Typical Cadence |
| :--- | :--- | :--- | :--- | :--- |
| **Unit / Integration Tests** | Yes | No | Free | Every commit / PR |
| **Deterministic / Trajectory Evals** | Yes | Structural only | Free–low | Every PR |
| **LLM-as-a-Judge Evals** | Approximate | Yes | Moderate | Release gate / nightly |
| **Human Annotation** | Ground truth | Yes (gold standard) | High | Calibration & audits |

## 17. Key Takeaways

- Good evaluation combines **curated datasets + layered evaluators + automated regression gates**.
- Always exhaust deterministic checks (route, schema, trajectory, required facts) before adding LLM-as-a-Judge evaluators.
- Turn real LangSmith production failures into new dataset rows to create a compounding quality flywheel.

## 18. Interview Questions & Answers

1. **Q: What is the difference between traditional unit testing and AI evaluation in LangGraph?**
   **A:** Unit testing asserts exact, deterministic code contracts for isolated functions and mocks. Evaluation measures end-to-end quality, tool-selection accuracy, groundedness, and semantic correctness across a curated dataset—often combining deterministic metrics with LLM-as-a-Judge rubrics.
2. **Q: Why should you prefer deterministic evaluators before reaching for LLM-as-a-Judge?**
   **A:** Deterministic checks are free, instantaneous, 100% reproducible, and unbiased. Reserve LLM-as-a-Judge strictly for open-ended semantic criteria (tone, faithfulness, completeness) that code assertions cannot reliably capture.
3. **Q: How do you mitigate bias in LLM-as-a-Judge evaluations?**
   **A:** Provide explicit rubrics and reference answers, prefer binary/anchored scales over vague 1–10 prompts, randomize A/B order in pairwise tests, avoid self-preference where feasible, and calibrate regularly against human-labeled samples.
4. **Q: What are the three levels of evaluation granularity for an agent?**
   **A:** Final-response evaluation (end answer quality), single-step evaluation (one node such as routing or retrieval), and trajectory evaluation (the ordered sequence of nodes/tools invoked).
5. **Q: How do offline evaluations and online monitoring work together?**
   **A:** Offline evals block known regressions before deployment; online monitoring scores sampled real traffic to discover novel failure modes, which are then added back into the offline golden dataset.

## 19. Official Documentation & References

- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability)
- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangChain Academy](https://academy.langchain.com/)
