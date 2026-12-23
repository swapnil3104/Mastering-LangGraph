"""Reference solutions for Module 16 / 01 — Beginner Exercises.

All graphs run fully offline with zero API keys using langgraph >= 1.0.0.
"""

from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph


# ---------------------------------------------------------------------------
# Drill 1: Linear Text Normalizer with an Accumulating Reducer
# ---------------------------------------------------------------------------
class TextState(TypedDict):
    raw_text: str
    cleaned_text: str
    word_count: int
    events: Annotated[list[str], operator.add]


def normalize_text(state: TextState) -> dict:
    """Strip surrounding whitespace and lowercase input text."""
    return {
        "cleaned_text": state["raw_text"].strip().lower(),
        "events": ["normalize"],
    }


def count_words(state: TextState) -> dict:
    """Count whitespace-separated tokens in the cleaned text."""
    cleaned = state["cleaned_text"]
    count = len(cleaned.split()) if cleaned else 0
    return {
        "word_count": count,
        "events": ["count_words"],
    }


def build_text_pipeline():
    builder = StateGraph(TextState)
    builder.add_node("normalize", normalize_text)
    builder.add_node("count_words", count_words)
    builder.add_edge(START, "normalize")
    builder.add_edge("normalize", "count_words")
    builder.add_edge("count_words", END)
    return builder.compile()


# ---------------------------------------------------------------------------
# Drill 2: Conditional Three-Way Grade Router
# ---------------------------------------------------------------------------
class GradeState(TypedDict):
    score: int
    grade: str
    events: Annotated[list[str], operator.add]


def route_grade(state: GradeState) -> Literal["a", "b", "c"]:
    """Choose a grading branch based on numeric score thresholds."""
    score = state["score"]
    if score >= 90:
        return "a"
    if score >= 75:
        return "b"
    return "c"


def assign_grade(letter: str):
    """Factory creating a pure node that assigns the given grade letter."""

    def _node(state: GradeState) -> dict:
        return {"grade": letter, "events": [f"grade_{letter}"]}

    return _node


def build_grade_router():
    builder = StateGraph(GradeState)
    builder.add_node("grade_a", assign_grade("A"))
    builder.add_node("grade_b", assign_grade("B"))
    builder.add_node("grade_c", assign_grade("C"))

    # Conditional routing directly from START avoids needing a no-op entry node.
    builder.add_conditional_edges(
        START,
        route_grade,
        {"a": "grade_a", "b": "grade_b", "c": "grade_c"},
    )
    builder.add_edge("grade_a", END)
    builder.add_edge("grade_b", END)
    builder.add_edge("grade_c", END)
    return builder.compile()


# ---------------------------------------------------------------------------
# Drill 3: Bounded Increment Cycle
# ---------------------------------------------------------------------------
class CounterState(TypedDict):
    value: int
    target: int
    steps: int
    events: Annotated[list[str], operator.add]


def increment(state: CounterState) -> dict:
    """Advance the counter by 1 and record the step number."""
    new_val = state["value"] + 1
    new_steps = state["steps"] + 1
    return {
        "value": new_val,
        "steps": new_steps,
        "events": [f"step_{new_val}"],
    }


def should_continue(state: CounterState) -> Literal["loop", "done"]:
    """Terminate once target is reached OR safety cap (10 steps) is hit."""
    if state["value"] < state["target"] and state["steps"] < 10:
        return "loop"
    return "done"


def build_counter_graph():
    builder = StateGraph(CounterState)
    builder.add_node("increment", increment)
    builder.add_edge(START, "increment")
    builder.add_conditional_edges(
        "increment",
        should_continue,
        {"loop": "increment", "done": END},
    )
    return builder.compile()


def main() -> None:
    text_app = build_text_pipeline()
    res1 = text_app.invoke(
        {"raw_text": "  Hello LangGraph!  ", "cleaned_text": "", "word_count": 0, "events": []}
    )
    assert res1["cleaned_text"] == "hello langgraph!"
    assert res1["word_count"] == 2
    assert res1["events"] == ["normalize", "count_words"]
    print("[Drill 1]", res1)

    grade_app = build_grade_router()
    for score, expected in [(95, "A"), (90, "A"), (88, "B"), (75, "B"), (74, "C")]:
        res2 = grade_app.invoke({"score": score, "grade": "", "events": []})
        assert res2["grade"] == expected
        if score == 88:
            print("[Drill 2]", res2)

    counter_app = build_counter_graph()
    res3 = counter_app.invoke({"value": 0, "target": 3, "steps": 0, "events": []})
    assert res3["value"] == 3
    assert res3["events"] == ["step_1", "step_2", "step_3"]
    print("[Drill 3]", res3)

    print("All beginner drills passed!")


if __name__ == "__main__":
    main()
