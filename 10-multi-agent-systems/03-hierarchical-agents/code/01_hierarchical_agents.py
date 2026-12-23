"""Runnable offline Hierarchical Agents example (langgraph >= 1.0.0).

Demonstrates two key LangGraph hierarchical patterns with zero API keys:
    1. Isolated-schema team subgraphs wrapped in ParentState <-> TeamState
       adapter nodes (private scratchpads NEVER leak to the parent):
           exec_supervisor -> research_team (research_lead <-> web_scout, docs_scout)
                           -> delivery_team (delivery_lead <-> drafter, qa_reviewer)
                           -> executive_synthesizer -> END
    2. Direct subgraph mounting with upward jump via Command(graph=Command.PARENT).
"""

from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command


# ---------------------------------------------------------------------------
# Subgraph 1: Research Team (private state schema)
# ---------------------------------------------------------------------------


class ResearchTeamState(TypedDict):
    """Private state for the research team subgraph."""

    objective: str
    raw_hits: Annotated[list[str], operator.add]  # Private — stays inside team.
    completed_scouts: Annotated[list[str], operator.add]
    team_summary: str


def research_lead(
    state: ResearchTeamState,
) -> Command[Literal["web_scout", "docs_scout", "research_summarize"]]:
    done = state["completed_scouts"]
    if "web" not in done:
        return Command(goto="web_scout")
    if "docs" not in done:
        return Command(goto="docs_scout")
    return Command(goto="research_summarize")


def web_scout(state: ResearchTeamState) -> dict[str, object]:
    return {
        "raw_hits": ["WEB_RAW: OIDC federation standard docs", "WEB_RAW: noise ad"],
        "completed_scouts": ["web"],
    }


def docs_scout(state: ResearchTeamState) -> dict[str, object]:
    return {
        "raw_hits": ["DOCS_RAW: 2 enterprise SSO blockers in backlog"],
        "completed_scouts": ["docs"],
    }


def research_summarize(state: ResearchTeamState) -> dict[str, object]:
    # Distill private raw_hits down to one clean summary string.
    useful = [h for h in state["raw_hits"] if "noise" not in h]
    return {
        "team_summary": (
            f"Verified OIDC/SAML2 requirements and 2 enterprise blockers "
            f"({len(useful)} sources distilled)."
        )
    }


def build_research_team():
    builder = StateGraph(ResearchTeamState)
    builder.add_node("research_lead", research_lead)
    builder.add_node("web_scout", web_scout)
    builder.add_node("docs_scout", docs_scout)
    builder.add_node("research_summarize", research_summarize)
    builder.add_edge(START, "research_lead")
    builder.add_edge("web_scout", "research_lead")
    builder.add_edge("docs_scout", "research_lead")
    builder.add_edge("research_summarize", END)
    return builder.compile()


# ---------------------------------------------------------------------------
# Subgraph 2: Delivery Team (private state schema)
# ---------------------------------------------------------------------------


class DeliveryTeamState(TypedDict):
    """Private state for the delivery team subgraph."""

    objective: str
    research_brief: str
    draft_versions: Annotated[list[str], operator.add]  # Private — stays inside team.
    revision: int
    qa_passed: bool
    team_summary: str


def delivery_lead(
    state: DeliveryTeamState,
) -> Command[Literal["drafter", "qa_reviewer", "delivery_summarize"]]:
    if state["qa_passed"]:
        return Command(goto="delivery_summarize")
    if len(state["draft_versions"]) == state["revision"] and state["revision"] > 0:
        return Command(goto="qa_reviewer")
    return Command(goto="drafter")


def drafter(state: DeliveryTeamState) -> dict[str, object]:
    rev = state["revision"] + 1
    suffix = " [QA Checklist Included]" if rev >= 2 else ""
    return {
        "revision": rev,
        "draft_versions": [f"Launch memo v{rev} based on: {state['research_brief']}{suffix}"],
    }


def qa_reviewer(
    state: DeliveryTeamState,
) -> Command[Literal["drafter", "delivery_summarize"]]:
    latest = state["draft_versions"][-1]
    if "QA Checklist" in latest:
        return Command(update={"qa_passed": True}, goto="delivery_summarize")
    return Command(update={"qa_passed": False}, goto="drafter")


def delivery_summarize(state: DeliveryTeamState) -> dict[str, object]:
    return {
        "team_summary": (
            f"Produced launch checklist and passed internal QA rubric (rev {state['revision']})."
        )
    }


def build_delivery_team():
    builder = StateGraph(DeliveryTeamState)
    builder.add_node("delivery_lead", delivery_lead)
    builder.add_node("drafter", drafter)
    builder.add_node("qa_reviewer", qa_reviewer)
    builder.add_node("delivery_summarize", delivery_summarize)
    builder.add_edge(START, "delivery_lead")
    builder.add_edge("drafter", "qa_reviewer")
    builder.add_edge("delivery_summarize", END)
    return builder.compile()


# ---------------------------------------------------------------------------
# Parent Graph: Executive Supervisor + Isolated Team Adapter Nodes
# ---------------------------------------------------------------------------


class TeamOutput(TypedDict):
    team: str
    summary: str


class ParentState(TypedDict):
    """Top-level state: receives distilled team summaries only."""

    goal: str
    completed_teams: Annotated[list[str], operator.add]
    team_outputs: Annotated[list[TeamOutput], operator.add]
    rounds: int
    max_rounds: int
    final_report: str
    parent_trace: Annotated[list[str], operator.add]


RESEARCH_TEAM = build_research_team()
DELIVERY_TEAM = build_delivery_team()


def exec_supervisor(
    state: ParentState,
) -> Command[Literal["research_team", "delivery_team", "executive_synthesizer"]]:
    if state["rounds"] >= state["max_rounds"]:
        return Command(
            update={"parent_trace": ["exec:max_rounds->synthesize"]},
            goto="executive_synthesizer",
        )
    done = state["completed_teams"]
    if "research" not in done:
        return Command(
            update={"rounds": state["rounds"] + 1, "parent_trace": ["exec->research"]},
            goto="research_team",
        )
    if "delivery" not in done:
        return Command(
            update={"rounds": state["rounds"] + 1, "parent_trace": ["exec->delivery"]},
            goto="delivery_team",
        )
    return Command(
        update={"parent_trace": ["exec:synthesize"]},
        goto="executive_synthesizer",
    )


def call_research_team(state: ParentState) -> dict[str, object]:
    """Adapter node isolating ResearchTeamState from ParentState."""
    team_result = RESEARCH_TEAM.invoke(
        {
            "objective": state["goal"],
            "raw_hits": [],
            "completed_scouts": [],
            "team_summary": "",
        }
    )
    return {
        "completed_teams": ["research"],
        "team_outputs": [{"team": "research", "summary": team_result["team_summary"]}],
    }


def call_delivery_team(state: ParentState) -> dict[str, object]:
    """Adapter node isolating DeliveryTeamState from ParentState."""
    research_brief = next(
        (o["summary"] for o in state["team_outputs"] if o["team"] == "research"),
        "No research brief available.",
    )
    team_result = DELIVERY_TEAM.invoke(
        {
            "objective": state["goal"],
            "research_brief": research_brief,
            "draft_versions": [],
            "revision": 0,
            "qa_passed": False,
            "team_summary": "",
        }
    )
    return {
        "completed_teams": ["delivery"],
        "team_outputs": [{"team": "delivery", "summary": team_result["team_summary"]}],
    }


def executive_synthesizer(state: ParentState) -> dict[str, object]:
    lines = [f"Goal: {state['goal']}"]
    for output in state["team_outputs"]:
        lines.append(f"[{output['team']}] {output['summary']}")
    return {
        "final_report": "\n".join(lines),
        "parent_trace": ["exec:done"],
    }


def build_parent_graph():
    builder = StateGraph(ParentState)
    builder.add_node("exec_supervisor", exec_supervisor)
    builder.add_node("research_team", call_research_team)
    builder.add_node("delivery_team", call_delivery_team)
    builder.add_node("executive_synthesizer", executive_synthesizer)
    builder.add_edge(START, "exec_supervisor")
    builder.add_edge("research_team", "exec_supervisor")
    builder.add_edge("delivery_team", "exec_supervisor")
    builder.add_edge("executive_synthesizer", END)
    return builder.compile()


# ---------------------------------------------------------------------------
# Bonus: Direct Subgraph + Command.PARENT Escalation Demo
# ---------------------------------------------------------------------------


class EscalationState(TypedDict):
    """Shared minimal schema for direct subgraph Command.PARENT jumping."""

    request: str
    route: str
    log: Annotated[list[str], operator.add]


def triage_check(state: EscalationState) -> Command:
    if "restricted" in state["request"].lower():
        # Jump directly out of the subgraph into the parent's human_review node.
        return Command(
            update={"route": "escalated", "log": ["child:command_parent->human_review"]},
            goto="human_review",
            graph=Command.PARENT,
        )
    return Command(
        update={"route": "normal", "log": ["child:ok"]},
        goto=END,
    )


def build_direct_parent_command_demo():
    child = StateGraph(EscalationState)
    child.add_node("triage_check", triage_check)
    child.add_edge(START, "triage_check")
    child_graph = child.compile()

    def standard_done(state: EscalationState) -> dict[str, object]:
        return {"log": ["parent:standard_done"]}

    def human_review(state: EscalationState) -> dict[str, object]:
        return {"log": ["parent:human_review"]}

    parent = StateGraph(EscalationState)
    parent.add_node("triage_team", child_graph)  # Direct subgraph mount.
    parent.add_node("standard_done", standard_done)
    parent.add_node("human_review", human_review)
    parent.add_edge(START, "triage_team")
    parent.add_edge("triage_team", "standard_done")
    parent.add_edge("standard_done", END)
    parent.add_edge("human_review", END)
    return parent.compile()


def main() -> None:
    """Run hierarchical team and Command.PARENT demos with assertions."""
    parent_graph = build_parent_graph()
    result = parent_graph.invoke(
        {
            "goal": "Launch Enterprise SSO Feature",
            "completed_teams": [],
            "team_outputs": [],
            "rounds": 0,
            "max_rounds": 4,
            "final_report": "",
            "parent_trace": [],
        },
        config={"recursion_limit": 20},
    )

    assert result["completed_teams"] == ["research", "delivery"]
    assert "raw_hits" not in result and "draft_versions" not in result
    assert "[research]" in result["final_report"]
    assert "[delivery]" in result["final_report"]
    assert result["parent_trace"] == [
        "exec->research",
        "exec->delivery",
        "exec:synthesize",
        "exec:done",
    ]

    # Verify direct subgraph Command.PARENT escalation.
    esc_graph = build_direct_parent_command_demo()
    esc_res = esc_graph.invoke({"request": "restricted payout", "route": "", "log": []})
    assert esc_res["route"] == "escalated"
    assert esc_res["log"] == ["child:command_parent->human_review", "parent:human_review"]

    norm_res = esc_graph.invoke({"request": "normal lookup", "route": "", "log": []})
    assert norm_res["route"] == "normal"
    assert norm_res["log"] == ["child:ok", "parent:standard_done"]

    print("=== Hierarchical Agents Demo (Offline) ===")
    print("Parent trace:", " -> ".join(result["parent_trace"]))
    print("Completed teams:", result["completed_teams"])
    print("Private keys leaked to parent? False")
    print("\nExecutive Deliverable:\n" + result["final_report"])
    print("\nCommand.PARENT Escalation Log:", esc_res["log"])
    print("\nAll assertions passed.")


if __name__ == "__main__":
    main()
