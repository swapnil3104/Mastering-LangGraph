"""Offline-runnable Code Review & Patch-Verify Agent using LangGraph >= 1.0.0.

Demonstrates:
- Dynamic ``Send`` fan-out across real Python AST analyzers (security, logic, style).
- Severity deduplication and ranking.
- Bounded auto-patch -> AST verify loop (safe bare-except repair).
- Human-in-the-loop ``interrupt()`` security sign-off for critical/high findings.

No API keys, network access, or unsafe execution of untrusted PR code required.
Run:
    pip install "langgraph>=1.0.0"
    python 15-real-world-projects/06-code-review-agent/code/01_code_review_agent.py
"""

from __future__ import annotations

import ast
import operator
import re
from typing import Annotated, Any, Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, Send, interrupt

Severity = Literal["critical", "high", "medium", "low"]
SEVERITY_RANK: dict[Severity, int] = {"critical": 4, "high": 3, "medium": 2, "low": 1}


class Finding(TypedDict):
    file: str
    line: int
    category: Literal["security", "logic", "style"]
    severity: Severity
    message: str
    auto_fixable: bool
    resolved: bool


class ReviewState(TypedDict):
    pr_id: str
    files: dict[str, str]
    raw_findings: Annotated[list[Finding], operator.add]
    findings: list[Finding]
    patched_files: dict[str, str]
    patch_verified: bool
    patch_attempts: int
    max_patch_attempts: int
    human_decision: Literal["not_required", "approved", "changes_requested"]
    verdict: Literal["approve", "request_changes", "blocked"]
    report_md: str
    audit_log: Annotated[list[str], operator.add]


class AnalyzerTaskState(TypedDict):
    filename: str
    code: str
    analyzer: Literal["security", "logic", "style"]


def dispatch_analyzers(state: ReviewState) -> list[Send] | str:
    tasks: list[Send] = []
    for filename, code in state["files"].items():
        for analyzer in ("security", "logic", "style"):
            tasks.append(
                Send("run_analyzer", {"filename": filename, "code": code, "analyzer": analyzer})
            )
    return tasks or "aggregate_findings"


def run_analyzer(state: AnalyzerTaskState) -> dict[str, Any]:
    """Perform safe static AST inspection without executing untrusted PR code."""
    filename = state["filename"]
    code = state["code"]
    analyzer = state["analyzer"]
    found: list[Finding] = []

    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        if analyzer == "logic":
            found.append(
                {
                    "file": filename,
                    "line": exc.lineno or 1,
                    "category": "logic",
                    "severity": "critical",
                    "message": f"SyntaxError: {exc.msg}",
                    "auto_fixable": False,
                    "resolved": False,
                }
            )
        return {"raw_findings": found, "audit_log": [f"analyzer[{analyzer}:{filename}]: syntax error"]}

    for node in ast.walk(tree):
        if analyzer == "security" and isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
                found.append(
                    {
                        "file": filename,
                        "line": node.lineno,
                        "category": "security",
                        "severity": "critical",
                        "message": f"Dangerous dynamic code execution via {node.func.id}()",
                        "auto_fixable": False,
                        "resolved": False,
                    }
                )
        elif analyzer == "logic":
            if isinstance(node, ast.ExceptHandler) and node.type is None:
                found.append(
                    {
                        "file": filename,
                        "line": node.lineno,
                        "category": "logic",
                        "severity": "medium",
                        "message": "Bare except: catches BaseException; use except Exception:",
                        "auto_fixable": True,
                        "resolved": False,
                    }
                )
            elif isinstance(node, ast.FunctionDef):
                for default in node.args.defaults:
                    if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                        found.append(
                            {
                                "file": filename,
                                "line": node.lineno,
                                "category": "logic",
                                "severity": "high",
                                "message": f"Mutable default argument in {node.name}()",
                                "auto_fixable": False,
                                "resolved": False,
                            }
                        )
        elif analyzer == "style" and isinstance(node, ast.FunctionDef):
            if not node.name.startswith("_") and ast.get_docstring(node) is None:
                found.append(
                    {
                        "file": filename,
                        "line": node.lineno,
                        "category": "style",
                        "severity": "low",
                        "message": f"Public function '{node.name}' is missing a docstring.",
                        "auto_fixable": False,
                        "resolved": False,
                    }
                )

    return {
        "raw_findings": found,
        "audit_log": [f"analyzer[{analyzer}:{filename}]: {len(found)} finding(s)"],
    }


def _has_unresolved_blocker(findings: list[Finding]) -> bool:
    return any(not f["resolved"] and f["severity"] in {"critical", "high"} for f in findings)


def aggregate_findings(
    state: ReviewState,
) -> Command[Literal["propose_patch", "security_signoff", "build_report"]]:
    seen: set[tuple[str, int, str, str]] = set()
    unique: list[Finding] = []
    for item in state["raw_findings"]:
        key = (item["file"], item["line"], item["category"], item["message"])
        if key not in seen:
            seen.add(key)
            unique.append(item)
    unique.sort(key=lambda f: (-SEVERITY_RANK[f["severity"]], f["file"], f["line"]))

    if any(f["auto_fixable"] and not f["resolved"] for f in unique):
        goto: Literal["propose_patch", "security_signoff", "build_report"] = "propose_patch"
    elif _has_unresolved_blocker(unique):
        goto = "security_signoff"
    else:
        goto = "build_report"

    return Command(
        goto=goto,
        update={
            "findings": unique,
            "audit_log": [f"aggregate_findings: {len(unique)} unique -> {goto}"],
        },
    )


def propose_patch(state: ReviewState) -> dict[str, Any]:
    """Deterministically patch bare except: clauses without mutating baseline files."""
    patched = dict(state["patched_files"] or state["files"])
    for filename, code in list(patched.items()):
        patched[filename] = re.sub(r"^(\s*)except\s*:", r"\1except Exception:", code, flags=re.MULTILINE)
    return {
        "patched_files": patched,
        "patch_attempts": state["patch_attempts"] + 1,
        "audit_log": [f"propose_patch: attempt={state['patch_attempts'] + 1}"],
    }


def verify_patch(
    state: ReviewState,
) -> Command[Literal["propose_patch", "security_signoff", "build_report"]]:
    """Verify patched syntax with ast.parse and confirm bare except: was eliminated."""
    ok = True
    for code in state["patched_files"].values():
        try:
            tree = ast.parse(code)
            if any(isinstance(n, ast.ExceptHandler) and n.type is None for n in ast.walk(tree)):
                ok = False
        except SyntaxError:
            ok = False

    updated_findings: list[Finding] = []
    for f in state["findings"]:
        if ok and f["auto_fixable"]:
            updated_findings.append({**f, "resolved": True})
        else:
            updated_findings.append(f)

    if not ok and state["patch_attempts"] < state["max_patch_attempts"]:
        return Command(
            goto="propose_patch",
            update={"patch_verified": False, "audit_log": ["verify_patch: failed -> retry"]},
        )

    next_node: Literal["security_signoff", "build_report"] = (
        "security_signoff" if _has_unresolved_blocker(updated_findings) else "build_report"
    )
    return Command(
        goto=next_node,
        update={
            "findings": updated_findings,
            "patch_verified": ok,
            "audit_log": [f"verify_patch: ok={ok} -> {next_node}"],
        },
    )


def security_signoff(state: ReviewState) -> dict[str, Any]:
    """Pause PR merge decision for human security approval on critical/high findings."""
    blockers = [f for f in state["findings"] if not f["resolved"] and f["severity"] in {"critical", "high"}]
    decision = interrupt(
        {
            "pr_id": state["pr_id"],
            "reason": "Unresolved critical/high findings require human review.",
            "blockers": blockers,
        }
    )
    approved = decision.get("approved") is True
    return {
        "human_decision": "approved" if approved else "changes_requested",
        "audit_log": [f"security_signoff: human_decision={'approved' if approved else 'changes_requested'}"],
    }


def build_report(state: ReviewState) -> dict[str, Any]:
    if state["human_decision"] == "changes_requested":
        verdict: Literal["approve", "request_changes", "blocked"] = "request_changes"
    elif _has_unresolved_blocker(state["findings"]) and state["human_decision"] != "approved":
        verdict = "blocked"
    else:
        verdict = "approve"

    lines = [f"# Code Review Report — {state['pr_id']}", f"**Verdict:** `{verdict}` | **Patch Verified:** `{state['patch_verified']}`", ""]
    if not state["findings"]:
        lines.append("No issues found.")
    else:
        for f in state["findings"]:
            status = "FIXED" if f["resolved"] else "OPEN"
            lines.append(f"- [{f['severity'].upper()}][{status}] `{f['file']}:{f['line']}` ({f['category']}): {f['message']}")

    return {
        "verdict": verdict,
        "report_md": "\n".join(lines),
        "audit_log": [f"build_report: verdict={verdict}"],
    }


def build_review_graph() -> Any:
    builder = StateGraph(ReviewState)
    builder.add_node("run_analyzer", run_analyzer)
    builder.add_node("aggregate_findings", aggregate_findings)
    builder.add_node("propose_patch", propose_patch)
    builder.add_node("verify_patch", verify_patch)
    builder.add_node("security_signoff", security_signoff)
    builder.add_node("build_report", build_report)

    builder.add_conditional_edges(START, dispatch_analyzers, ["run_analyzer", "aggregate_findings"])
    builder.add_edge("run_analyzer", "aggregate_findings")
    builder.add_edge("propose_patch", "verify_patch")
    builder.add_edge("security_signoff", "build_report")
    builder.add_edge("build_report", END)

    return builder.compile(checkpointer=InMemorySaver())


def make_input(pr_id: str, files: dict[str, str]) -> ReviewState:
    return {
        "pr_id": pr_id,
        "files": files,
        "raw_findings": [],
        "findings": [],
        "patched_files": {},
        "patch_verified": False,
        "patch_attempts": 0,
        "max_patch_attempts": 2,
        "human_decision": "not_required",
        "verdict": "approve",
        "report_md": "",
        "audit_log": [],
    }


def main() -> None:
    graph = build_review_graph()

    # Scenario 1: Clean PR passes without patching or interruption.
    clean = graph.invoke(
        make_input("PR-101", {"math_utils.py": 'def add(a: int, b: int) -> int:\n    """Add two integers."""\n    return a + b\n'}),
        config={"configurable": {"thread_id": "pr-101"}},
    )
    print(f"[Clean PR] verdict={clean['verdict']} findings={len(clean['findings'])}")
    assert clean["verdict"] == "approve" and len(clean["findings"]) == 0

    # Scenario 2: Risky PR has eval() (critical), bare except: (auto-fixable), missing docstring (low).
    risky_code = (
        "def compute(expr):\n"
        "    try:\n"
        "        return eval(expr)\n"
        "    except:\n"
        "        return 0\n"
    )
    cfg2 = {"configurable": {"thread_id": "pr-102"}}
    paused = graph.invoke(make_input("PR-102", {"calc.py": risky_code}), config=cfg2)
    assert "__interrupt__" in paused, "Expected security interrupt for eval()"
    print(f"[Risky PR] Interrupted for security review: {paused['__interrupt__'][0].value['blockers']}")

    final = graph.invoke(Command(resume={"approved": False}), config=cfg2)
    print(f"[Risky PR] Final verdict={final['verdict']} patch_verified={final['patch_verified']} findings={len(final['findings'])}")
    assert final["patch_verified"] is True
    assert "except Exception:" in final["patched_files"]["calc.py"]
    assert final["verdict"] == "request_changes"
    assert any(f["category"] == "security" and not f["resolved"] for f in final["findings"])
    print("All assertions passed.")


if __name__ == "__main__":
    main()
