"""Deterministic offline unit tests verifying core StateGraph patterns."""

from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph


class CounterState(TypedDict):
    value: int
    events: Annotated[list[str], operator.add]


def test_linear_stategraph_and_reducer() -> None:
    """Verify sequential nodes return deltas and reducers accumulate lists."""

    def step_add(state: CounterState) -> dict:
        return {"value": state["value"] + 2, "events": ["added_2"]}

    def step_double(state: CounterState) -> dict:
        return {"value": state["value"] * 2, "events": ["doubled"]}

    builder = StateGraph(CounterState)
    builder.add_node("add", step_add)
    builder.add_node("double", step_double)
    builder.add_edge(START, "add")
    builder.add_edge("add", "double")
    builder.add_edge("double", END)

    app = builder.compile()
    result = app.invoke({"value": 3, "events": []})

    assert result["value"] == 10
    assert result["events"] == ["added_2", "doubled"]


def test_conditional_routing_cycle_terminates() -> None:
    """Verify bounded cyclic execution terminates at the target condition."""

    def increment(state: CounterState) -> dict:
        return {"value": state["value"] + 1, "events": [f"step_{state['value'] + 1}"]}

    def route(state: CounterState) -> Literal["loop", "done"]:
        return "loop" if state["value"] < 3 else "done"

    builder = StateGraph(CounterState)
    builder.add_node("inc", increment)
    builder.add_edge(START, "inc")
    builder.add_conditional_edges("inc", route, {"loop": "inc", "done": END})

    app = builder.compile()
    result = app.invoke({"value": 0, "events": []})

    assert result["value"] == 3
    assert result["events"] == ["step_1", "step_2", "step_3"]
