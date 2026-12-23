"""Interactive CLI quiz runner for LangGraph Mastery (stdlib only).

Run interactively:
    python 16-practice-and-assessments/05-quizzes/code/01_quiz_runner.py

Validate question bank non-interactively:
    python 16-practice-and-assessments/05-quizzes/code/01_quiz_runner.py --self-check
"""

from __future__ import annotations

import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class Question:
    prompt: str
    options: tuple[str, str, str, str]
    answer: str
    explanation: str


QUESTIONS: tuple[Question, ...] = (
    Question(
        prompt="What happens when two parallel nodes update the same unannotated TypedDict key?",
        options=(
            "A) Second node wins silently",
            "B) Auto-merged into a list",
            "C) LangGraph raises InvalidUpdateError",
            "D) Runs sequentially instead",
        ),
        answer="C",
        explanation="Default LastValue channels reject multiple writes in one super-step. Add a reducer via Annotated.",
    ),
    Question(
        prompt="What does add_messages do when a returned message matches an existing message ID?",
        options=(
            "A) Appends a duplicate",
            "B) Upserts (replaces) in place",
            "C) Deletes both messages",
            "D) Raises ValueError",
        ),
        answer="B",
        explanation="add_messages is ID-aware: matching IDs update in place; RemoveMessage deletes by ID.",
    ),
    Question(
        prompt="Which StateGraph parameter replaces deprecated config_schema in LangGraph v1.0?",
        options=("A) runtime_schema", "B) context_schema", "C) env_schema", "D) settings_schema"),
        answer="B",
        explanation="context_schema types immutable per-run dependencies injected via Runtime[Context].",
    ),
    Question(
        prompt="Which primitive spawns dynamic parallel map-reduce workers with per-worker payloads?",
        options=("A) Command", "B) Send", "C) RetryPolicy", "D) RemoveMessage"),
        answer="B",
        explanation="Return [Send('worker', payload) for ...] from a conditional edge.",
    ),
    Question(
        prompt="From inside a subgraph node, how do you jump to a node in the parent graph?",
        options=(
            "A) Command(goto='target')",
            "B) Command(goto='target', graph=Command.PARENT)",
            "C) Send('target', state)",
            "D) add_edge('sub', 'target')",
        ),
        answer="B",
        explanation="graph=Command.PARENT directs the transition in the parent graph namespace.",
    ),
    Question(
        prompt="Which import replaces deprecated langgraph.prebuilt.create_react_agent in v1.0?",
        options=(
            "A) from langgraph.agents import build_agent",
            "B) from langchain.agents import create_agent",
            "C) from langchain_core.agents import react_agent",
            "D) from langgraph.graph import AgentGraph",
        ),
        answer="B",
        explanation="LangChain v1.0 unifies high-level agent creation under langchain.agents.create_agent.",
    ),
    Question(
        prompt="How do you resume a graph paused at interrupt(payload)?",
        options=(
            "A) app.invoke(initial_input, config=cfg)",
            "B) app.resume(value)",
            "C) app.invoke(Command(resume=value), config=cfg)",
            "D) app.update_state(cfg, {'resume': value})",
        ),
        answer="C",
        explanation="Pass Command(resume=value) with the same configurable.thread_id.",
    ),
    Question(
        prompt="Which stream_mode emits {node_name: partial_update} per completed node?",
        options=("A) 'values'", "B) 'updates'", "C) 'messages'", "D) 'debug'"),
        answer="B",
        explanation="'updates' emits deltas per node; 'values' emits full state snapshots after each super-step.",
    ),
)


def self_check() -> int:
    for idx, q in enumerate(QUESTIONS, start=1):
        assert q.answer in {"A", "B", "C", "D"}, f"Invalid answer on Q{idx}"
        assert len(q.options) == 4, f"Expected 4 options on Q{idx}"
        assert q.explanation.strip(), f"Missing explanation on Q{idx}"
    print(f"[OK] Validated {len(QUESTIONS)} quiz questions.")
    return 0


def run_interactive() -> int:
    score = 0
    print("=== LangGraph Mastery Quick Quiz ===\n")
    for idx, q in enumerate(QUESTIONS, start=1):
        print(f"Q{idx}. {q.prompt}")
        for opt in q.options:
            print(f"  {opt}")
        raw = input("Your answer (A/B/C/D): ").strip().upper()
        if raw == q.answer:
            score += 1
            print(f"Correct! {q.explanation}\n")
        else:
            print(f"Incorrect (expected {q.answer}). {q.explanation}\n")
    print(f"Final score: {score}/{len(QUESTIONS)}")
    return 0


if __name__ == "__main__":
    if "--self-check" in sys.argv:
        raise SystemExit(self_check())
    raise SystemExit(run_interactive())
