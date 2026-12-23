"""Verify local Python environment and core LangGraph installation.

Uses ``importlib`` for dynamic loading of ``langgraph.graph`` so this script
can report actionable diagnostics even before ``langgraph`` is installed.

Run from the repository root:
    python 00-foundations/02-environment-setup/code/01_setup_verification.py
"""

from __future__ import annotations

import importlib
import importlib.metadata
import sys
from typing import Any, TypedDict

REQUIRED_PACKAGES: list[str] = ["langgraph", "pydantic"]
OPTIONAL_PACKAGES: list[str] = [
    "langchain",
    "langchain-core",
    "python-dotenv",
    "grandalf",
    "pytest",
]


def check_python_version() -> bool:
    """Check that the active interpreter satisfies Python >= 3.11.

    Returns:
        ``True`` if the running Python version is 3.11 or newer.
    """
    major, minor, micro = sys.version_info[:3]
    ok = (major, minor) >= (3, 11)
    status = "OK" if ok else "FAIL"
    print(f"[{status}] Python version: {major}.{minor}.{micro} (requires >= 3.11)")
    return ok


def check_packages(packages: list[str], required: bool) -> bool:
    """Verify whether each distribution name is installed in this environment.

    Args:
        packages: List of PyPI distribution names to inspect.
        required: If ``True``, missing packages fail the overall check.

    Returns:
        ``True`` if all required packages are found (or if ``required`` is ``False``).
    """
    all_ok = True
    for pkg in packages:
        try:
            version = importlib.metadata.version(pkg)
            print(f"[OK] {pkg} == {version}")
        except importlib.metadata.PackageNotFoundError:
            label = "MISSING" if required else "OPTIONAL (not installed)"
            print(f"[{label}] {pkg}")
            if required:
                all_ok = False
    return all_ok


def run_smoke_graph() -> bool:
    """Compile and execute a minimal single-node ``StateGraph`` smoke test.

    Returns:
        ``True`` if the compiled graph returns the expected transformed state.
    """
    try:
        # Dynamic import keeps diagnostic output clean if langgraph is missing.
        langgraph_graph = importlib.import_module("langgraph.graph")
        StateGraph = langgraph_graph.StateGraph
        START = langgraph_graph.START
        END = langgraph_graph.END

        class PingState(TypedDict):
            """Minimal state schema for the ping-pong smoke test."""

            message: str

        def pong(state: PingState) -> dict[str, Any]:
            """Append ``-> pong`` to verify partial state updates work."""
            return {"message": f"{state['message']} -> pong"}

        builder = StateGraph(PingState)
        builder.add_node("pong", pong)
        builder.add_edge(START, "pong")
        builder.add_edge("pong", END)

        app = builder.compile()
        result = app.invoke({"message": "ping"})
        print(f"[OK] Smoke graph result: {result}")
        return bool(result.get("message") == "ping -> pong")
    except Exception as exc:
        print(f"[FAIL] Smoke graph execution failed: {exc}")
        return False


def main() -> int:
    """Run all environment checks and return a process exit code.

    Returns:
        ``0`` when Python, required packages, and the smoke graph pass; ``1`` otherwise.
    """
    print("=== LangGraph Environment Verification ===")
    py_ok = check_python_version()
    req_ok = check_packages(REQUIRED_PACKAGES, required=True)
    check_packages(OPTIONAL_PACKAGES, required=False)

    graph_ok = False
    if req_ok:
        graph_ok = run_smoke_graph()
    else:
        print("[SKIP] Smoke graph skipped because required packages are missing.")

    if py_ok and req_ok and graph_ok:
        print("\nEnvironment is ready for Mastering LangGraph!")
        return 0

    print("\nFix the [FAIL]/[MISSING] items above and re-run this script.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
