"""Compact offline demos of frequently whiteboarded LangGraph interview patterns.

Targets langgraph >= 1.0.0 with zero API keys required.
"""

from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command


class InterviewState(TypedDict):
    query: str
    specialist: str
    trace: Annotated[list[str], operator.add]
    answer: str


def supervisor(state: InterviewState) -> Command[Literal["billing", "technical"]]:
    """Single-step update + route demonstrating Command handoff pattern."""
    q = state["query"].lower()
    if "invoice" in q or "refund" in q:
        return Command(
            update={"specialist": "billing", "trace": ["supervisor->billing"]},
            goto="billing",
        )
    return Command(
        update={"specialist": "technical", "trace": ["supervisor->technical"]},
        goto="technical",
    )


def billing(state: InterviewState) -> dict:
    return {
        "answer": f"Billing handled: {state['query']}",
        "trace": ["billing_done"],
    }


def technical(state: InterviewState) -> dict:
    return {
        "answer": f"Tech support handled: {state['query']}",
        "trace": ["technical_done"],
    }


def build_supervisor_demo():
    builder = StateGraph(InterviewState)
    builder.add_node("supervisor", supervisor)
    builder.add_node("billing", billing)
    builder.add_node("technical", technical)
    builder.add_edge(START, "supervisor")
    builder.add_edge("billing", END)
    builder.add_edge("technical", END)
    return builder.compile()


def main() -> None:
    app = build_supervisor_demo()
    res = app.invoke({"query": "Need refund for invoice #42", "specialist": "", "trace": [], "answer": ""})
    assert res["specialist"] == "billing"
    assert res["trace"] == ["supervisor->billing", "billing_done"]
    print("Supervisor demo:", res)


if __name__ == "__main__":
    main()
