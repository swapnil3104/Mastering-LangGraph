# Notes — Code Review Agent

> Module: **15 — Real-World Projects** | Project: **06 — Code Review Agent**

## 1. Introduction

Automated pull-request review cuts reviewer toil by catching repetitive style issues, subtle bugs, and dangerous patterns early. However, running a single monolithic LLM over a diff misses systematic checks and can hallucinate fake line numbers. A **LangGraph Code Review Agent** splits review into deterministic specialist analyzers running in parallel, verifies any suggested auto-patch before recommending it, and escalates high-severity security risks to human maintainers.

## 2. Problem Statement & Scope

**Problem:** Review a Python pull request consisting of multiple files, produce accurate severity-ranked findings grounded in real line numbers, safely propose and verify auto-fixes for low-risk defects, and enforce human sign-off whenever critical/high security vulnerabilities appear.

**In Scope:**
- PR file parsing and diff metadata ingestion.
- Dynamic `Send` fan-out across three analyzers: `style`, `security`, and `logic` (using real Python `ast` parsing).
- Finding deduplication and severity ranking (`critical > high > medium > low`).
- Bounded auto-patch → verify loop (`ast.parse` syntax check + mock unit test check).
- HITL `interrupt()` gate when any `critical` or `high` finding remains unresolved.
- Structured Markdown review report generation with merge verdict (`approve`, `request_changes`, `blocked`).

**Out of Scope (offline capstone):**
- GitHub/GitLab webhook integration and executing untrusted PR code inside Docker/Firecracker sandboxes (covered under production considerations).

## 3. Why LangGraph Fits

- **Concurrent Specialist Checks (`Send`):** Security, style, and logic checks are independent and embarrassingly parallel across files.
- **Self-Healing Patch–Verify Loop:** Auto-patches must be verified and retried (bounded) if syntax/tests fail before presenting them to humans.
- **Explicit Security Escalation (`interrupt()`):** Critical findings cleanly suspend the PR decision until a security owner approves or blocks merge.

## 4. Core Concepts & State Schema Design

- **`Finding` (`TypedDict`):** `id`, `file`, `line`, `category` (`style|security|logic`), `severity` (`critical|high|medium|low`), `message`, `auto_fixable: bool`, `resolved: bool`.
- **`ReviewState` (`TypedDict`):**
  - `pr_id`: pull request identifier.
  - `files`: `dict[str, str]` mapping relative filename → Python source.
  - `raw_findings`: `Annotated[list[Finding], operator.add]` collecting parallel analyzer results.
  - `findings`: deduplicated, severity-sorted findings.
  - `patched_files`: `dict[str, str]` holding proposed patched code.
  - `patch_verified`: `bool`.
  - `patch_attempts` / `max_patch_attempts`: bounded fix-loop counters.
  - `human_decision`: `"not_required" | "approved" | "changes_requested"`.
  - `verdict`: `"approve" | "request_changes" | "blocked"`.
  - `report_md`: final Markdown review comment.
  - `audit_log`: `Annotated[list[str], operator.add]`.
- **`AnalyzerTaskState` (private `Send` payload):** `filename`, `code`, `analyzer`.

## 5. How It Works Internally

1. **`dispatch_analyzers`:** Emits `Send("run_analyzer", {"filename": f, "code": src, "analyzer": a})` for every `(file, analyzer)` pair (`3 × N` parallel tasks).
2. **`run_analyzer`:** Uses Python `ast.parse` + `ast.walk` to inspect code safely without executing it:
   - `security`: flags `eval(...)`, `exec(...)`, and `subprocess.*(..., shell=True)` as `critical`/`high`.
   - `logic`: flags bare `except:` clauses (swallowing `KeyboardInterrupt`/`SystemExit`) as `medium` (`auto_fixable=True`) and mutable default arguments (`def f(x=[])`) as `high`.
   - `style`: flags public functions missing docstrings as `low`.
3. **`aggregate_findings`:** Deduplicates by `(file, line, category, message)` and sorts by severity rank.
4. **`route_after_aggregate`:** If any `auto_fixable` finding exists → `propose_patch`; else if unresolved `critical`/`high` exists → `security_signoff`; else → `build_report`.
5. **`propose_patch`:** Applies safe deterministic patch (e.g., replaces bare `except:` with `except Exception:`) and marks those findings resolved.
6. **`verify_patch`:** Parses every patched file with `ast.parse` and runs a mock static assertion suite (confirming no bare `except:` remains). If failed and `patch_attempts < max_patch_attempts` → retry `propose_patch`; else route to `security_signoff` (if critical/high remain) or `build_report`.
7. **`security_signoff`:** Calls `interrupt()` with the critical/high finding list so a human reviewer explicitly decides `"approve"` or `"changes_requested"`.
8. **`build_report`:** Renders Markdown PR summary table, patch status, and final merge verdict.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    START([START]) -->|"Send() file x analyzer"| AST1["run_analyzer<br/>(security)"]
    START -->|"Send() file x analyzer"| AST2["run_analyzer<br/>(logic)"]
    START -->|"Send() file x analyzer"| AST3["run_analyzer<br/>(style)"]
    AST1 -->|"operator.add"| AGG["aggregate_findings<br/>(Dedupe + rank severity)"]
    AST2 -->|"operator.add"| AGG
    AST3 -->|"operator.add"| AGG
    AGG -->|"auto_fixable"| PAT["propose_patch<br/>(Apply safe fix)"]
    PAT --> VER["verify_patch<br/>(ast.parse + checks)"]
    VER -->|"Fail & attempts left"| PAT
    VER -->|"critical/high remain"| HITL["security_signoff<br/>(interrupt() HITL)"]
    AGG -->|"no fix & critical/high"| HITL
    VER -->|"clean / low only"| REP["build_report<br/>(Markdown PR comment)"]
    AGG -->|"clean / low only"| REP
    HITL --> REP
    REP --> END([END])
```

## 7. Important APIs, Classes, Methods, and Parameters

| API | Module | Role in This Project |
| :--- | :--- | :--- |
| `ast.parse`, `ast.walk` | stdlib `ast` | Real static inspection and syntax verification without executing PR code |
| `Send(node, payload)` | `langgraph.types` | Runs `file × analyzer` tasks concurrently |
| `operator.add` | stdlib `operator` | Safely aggregates `raw_findings` and `audit_log` |
| `Command(goto=..., update=...)` | `langgraph.types` | Dynamic branching after aggregation and patch verification |
| `interrupt(payload)` + `Command(resume=...)` | `langgraph.types` | Human security sign-off gate for critical/high findings |
| `InMemorySaver` | `langgraph.checkpoint.memory` | Checkpoints PR review state across pauses |

## 8. Syntax & Code Explanations

**Static AST Detection (Zero Code Execution Risk):**
```python
tree = ast.parse(code)
for node in ast.walk(tree):
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
        findings.append({... "severity": "critical", ...})
```
Using `ast.parse` instead of importing or executing PR code prevents arbitrary code execution inside the review worker.

## 9. Step-by-Step Implementation

1. Define `Finding`, `ReviewState`, and `AnalyzerTaskState`.
2. Implement `run_analyzer` supporting `security`, `logic`, and `style` AST passes.
3. Implement `aggregate_findings` with deduplication and severity ranking.
4. Implement `propose_patch` and `verify_patch` (bounded by `max_patch_attempts`).
5. Implement `security_signoff` using `interrupt()`.
6. Implement `build_report` to generate a GitHub-ready Markdown summary and merge verdict.
7. Compile with `InMemorySaver()` and test both a clean PR (no interrupt) and a risky PR (auto-patch + security `interrupt()`).

## 10. Practical Architecture Code (`langgraph>=1.0.0`)

See [code/01_code_review_agent.py](./code/01_code_review_agent.py). It parses real Python ASTs offline, applies and verifies a real patch, and enforces human sign-off on `eval()`.

## 11. Expected Output

> **Note:** `langgraph` is not preinstalled in this audit environment; output below is **illustrative** of running `code/01_code_review_agent.py` with `langgraph>=1.0.0`.

```text
[Clean PR] verdict=approve findings=0
[Risky PR] Interrupted for security review: [{'file': 'calc.py', 'line': 3, 'severity': 'critical', ...}]
[Risky PR] Final verdict=request_changes patch_verified=True findings=3
All assertions passed.
```

## 12. Real-World Production Deployment Considerations

- **Isolated Test Sandbox:** When running real pytest suites on patched PR code, execute inside ephemeral, network-disabled containers (gVisor/Firecracker) with strict CPU/memory/time limits.
- **Diff-Only Scoping:** Only report findings on *changed diff hunks* (not pre-existing legacy lines) to avoid noisy review fatigue.
- **Hybrid Rule + LLM Review:** Run deterministic linters/SAST first (`ruff`, `bandit`, `semgrep`, `mypy`); invoke the LLM reviewer only for semantic design bugs, edge cases, and patch generation.
- **Idempotent PR Comments:** Update a single sticky PR comment (keyed by commit SHA) instead of spamming duplicate comments on every push.

## 13. Advantages & Limitations

**Advantages:**
- Real line-numbered findings from AST inspection avoid hallucinated review comments.
- Verifying patches before recommending them cuts broken auto-fix noise.
- Mandatory human gate prevents silent rubber-stamping of critical vulnerabilities.

**Limitations:**
- Simple AST rules catch syntax/pattern bugs well but miss cross-file architectural flaws (where LLM semantic passes shine).
- Regex/text patching (`except:`) can be fragile on nested indentation or string literals compared to CST tools like `libcst`.

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Running PR tests directly on the host machine | Arbitrary code execution / credential theft | Always isolate PR execution in ephemeral network-less sandboxes |
| Auto-merging LLM-generated patches without human review | Subtle regressions shipped to `main` | Require passing CI + human approval on security/high-risk changes |
| Commenting on unchanged legacy lines | Developers mute the bot | Intersect findings against unified-diff added/modified line ranges |
| Missing `SyntaxError` handling in `ast.parse` | Whole review crashes on WIP draft PRs | Catch `SyntaxError` and emit a structured `critical` finding instead |

## 15. Best Practices

- Keep deterministic SAST checks as the fast, reliable backbone; layer LLM critique on top.
- Track **actionable acceptance rate** (how often devs accept vs. dismiss bot comments) as the north-star metric.
- Always separate *finding discovery* from *auto-patch execution* so read-only reviews remain fast and safe.

## 16. Comparison with Alternative Designs

| Dimension | CI Linter Only | Single LLM Diff Review | Hybrid LangGraph Review Agent |
| :--- | :--- | :--- | :--- |
| Zero-hallucination line checks | High | Low–Medium | High (AST/SAST backbone) |
| Semantic/design feedback | None | Good | Good (via specialist analyzer) |
| Verified auto-patches | Limited | Unverified suggestions | Bounded patch–verify loop |
| Security escalation gate | Exit code only | None | Native `interrupt()` sign-off |

## 17. Key Takeaways

- Never execute untrusted PR code inside your orchestration process—parse statically or isolate in sandboxes.
- Parallel `Send` specialist analyzers keep PR reviews fast and modular.
- Always pair auto-patching with deterministic verification and human security sign-off.

## 18. Interview Questions & Answers

**Q1. Why combine deterministic AST/SAST analyzers with LLM reviewers instead of letting an LLM review everything?**
Deterministic tools (`ast`, `ruff`, `semgrep`, `bandit`) are cheap, fast, reproducible, and produce exact line numbers with zero hallucinations. LLMs excel at *semantic* questions (race conditions, missing edge cases, readability, generating patches). Combining them gives high precision without wasting tokens on trivial syntax checks.

**Q2. How do you safely execute unit tests for an auto-patched PR?**
Never run untrusted code in the LangGraph worker process. Dispatch the patched diff to an ephemeral, resource-capped, network-disabled container (e.g., Firecracker microVM or gVisor pod) with no access to production secrets or internal VPC endpoints.

**Q3. How do you handle a PR whose `ast.parse` fails because of a syntax error?**
Catch `SyntaxError` inside `run_analyzer`, record a structured `critical` finding containing `err.lineno` and `err.msg`, and skip patching/testing cleanly rather than crashing the graph.

**Q4. Why avoid letting the patch loop overwrite original `files` in place?**
Keeping `files` immutable and writing candidate fixes to `patched_files` preserves the exact baseline diff, simplifies rollback/comparison if a patch fails verification, and ensures analyzers always reference original PR line numbers.

**Q5. What metric best measures whether developers trust an automated code review agent?**
**Finding acceptance / fix rate** (percentage of comments resolved by a subsequent commit or accepted suggestion) paired with **false-positive dismissal rate**. If precision drops below ~80%, developers stop reading bot comments entirely.

## 19. Official Documentation & References

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Use the Graph API (`Send`, `Command`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Interrupts (HITL)](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)
