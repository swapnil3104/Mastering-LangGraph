"""Runnable offline Specialized Agents example (langgraph >= 1.0.0).

Demonstrates genuine multi-agent specialization with zero API keys:
    1. Declarative AgentSpec registry (model tier, capabilities, tool scope).
    2. Startup least-privilege policy validation (blocks write tools on read_only roles).
    3. Immutable RoleContext injected via context_schema + Runtime[RoleContext].
    4. Cost accounting comparing tiered routing vs. all-reasoning execution.
"""

from __future__ import annotations

import operator
from dataclasses import dataclass
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime

ModelTier = Literal["fast", "balanced", "reasoning"]

WRITE_TOOLS: frozenset[str] = frozenset({"db_delete", "issue_refund", "deploy_prod"})

TIER_COST_PER_STEP: dict[ModelTier, float] = {
    "fast": 0.001,
    "balanced": 0.005,
    "reasoning": 0.020,
}


@dataclass(frozen=True)
class AgentSpec:
    """Declarative specification for one specialized agent role."""

    name: str
    model_tier: ModelTier
    capabilities: tuple[str, ...]
    allowed_tools: tuple[str, ...]
    system_prompt: str
    read_only: bool = True


AGENT_REGISTRY: dict[str, AgentSpec] = {
    "triage": AgentSpec(
        name="triage",
        model_tier="fast",
        capabilities=("classify", "route"),
        allowed_tools=(),
        system_prompt="Classify user intent concisely.",
        read_only=True,
    ),
    "sql_analyst": AgentSpec(
        name="sql_analyst",
        model_tier="balanced",
        capabilities=("sql", "metrics", "revenue"),
        allowed_tools=("sql_read", "schema_lookup"),
        system_prompt="Answer quantitative questions using read-only SQL tools.",
        read_only=True,
    ),
    "compliance_auditor": AgentSpec(
        name="compliance_auditor",
        model_tier="reasoning",
        capabilities=("compliance", "policy", "audit"),
        allowed_tools=("policy_lookup", "calc"),
        system_prompt="Verify regulatory and policy requirements rigorously.",
        read_only=True,
    ),
    "writer": AgentSpec(
        name="writer",
        model_tier="fast",
        capabilities=("draft", "summarize"),
        allowed_tools=(),
        system_prompt="Format structured findings into clear executive prose.",
        read_only=True,
    ),
}


def validate_registry(registry: dict[str, AgentSpec]) -> None:
    """Enforce least-privilege tool scoping at startup before serving traffic."""
    for spec in registry.values():
        if spec.read_only:
            forbidden = set(spec.allowed_tools) & WRITE_TOOLS
            if forbidden:
                raise ValueError(
                    f"read_only agent '{spec.name}' cannot hold write tools: {sorted(forbidden)}"
                )


@dataclass(frozen=True)
class RoleContext:
    """Immutable per-request runtime permissions excluded from checkpoints."""

    tenant_id: str
    allow_compliance_tools: bool = True


class SpecialistState(TypedDict):
    """State tracking capability routing, role outputs, and cost metrics."""

    request: str
    selected_specialist: str
    specialist_output: str
    final_answer: str
    tiered_cost: float
    all_reasoning_cost: float
    execution_log: Annotated[list[str], operator.add]


def triage_node(state: SpecialistState) -> dict[str, object]:
    """Fast-tier node selecting the best specialist by required capability."""
    q = state["request"].lower()
    if any(k in q for k in ("compliance", "policy", "audit")):
        chosen = "compliance_auditor"
    elif any(k in q for k in ("sql", "revenue", "metrics")):
        chosen = "sql_analyst"
    else:
        chosen = "writer"

    step_cost = TIER_COST_PER_STEP[AGENT_REGISTRY["triage"].model_tier]
    return {
        "selected_specialist": chosen,
        "tiered_cost": state["tiered_cost"] + step_cost,
        "all_reasoning_cost": state["all_reasoning_cost"] + TIER_COST_PER_STEP["reasoning"],
        "execution_log": [f"triage(fast)->{chosen}"],
    }


def execute_specialist_node(
    state: SpecialistState,
    runtime: Runtime[RoleContext],
) -> dict[str, object]:
    """Invoke the chosen specialist respecting immutable runtime permissions."""
    spec = AGENT_REGISTRY[state["selected_specialist"]]
    if spec.name == "compliance_auditor" and not runtime.context.allow_compliance_tools:
        output = "Denied by runtime RoleContext policy (allow_compliance_tools=False)."
    elif spec.name == "sql_analyst":
        output = f"[{runtime.context.tenant_id}] Queried read-only metrics: Q3 ARR = $4.2M."
    elif spec.name == "compliance_auditor":
        output = f"[{runtime.context.tenant_id}] Policy audit passed (SOC2 control verified)."
    else:
        output = f"[{runtime.context.tenant_id}] Drafted concise response with zero tools."

    step_cost = TIER_COST_PER_STEP[spec.model_tier]
    return {
        "specialist_output": output,
        "tiered_cost": state["tiered_cost"] + step_cost,
        "all_reasoning_cost": state["all_reasoning_cost"] + TIER_COST_PER_STEP["reasoning"],
        "execution_log": [f"{spec.name}({spec.model_tier}):tools={list(spec.allowed_tools)}"],
    }


def writer_format_node(state: SpecialistState) -> dict[str, object]:
    """Fast-tier formatter polishing the specialist output for the user."""
    step_cost = TIER_COST_PER_STEP[AGENT_REGISTRY["writer"].model_tier]
    return {
        "final_answer": f"Final Response -> {state['specialist_output']}",
        "tiered_cost": state["tiered_cost"] + step_cost,
        "all_reasoning_cost": state["all_reasoning_cost"] + TIER_COST_PER_STEP["reasoning"],
        "execution_log": ["writer(fast):formatted"],
    }


def build_specialist_graph():
    builder = StateGraph(SpecialistState, context_schema=RoleContext)
    builder.add_node("triage", triage_node)
    builder.add_node("execute_specialist", execute_specialist_node)
    builder.add_node("writer_format", writer_format_node)

    builder.add_edge(START, "triage")
    builder.add_edge("triage", "execute_specialist")
    builder.add_edge("execute_specialist", "writer_format")
    builder.add_edge("writer_format", END)
    return builder.compile()


def main() -> None:
    """Validate registry policy, runtime enforcement, and model-tier cost savings."""
    validate_registry(AGENT_REGISTRY)

    # Confirm least-privilege validator rejects misconfigured write-tool grants.
    bad_registry = {
        "writer": AgentSpec(
            name="writer",
            model_tier="fast",
            capabilities=("draft",),
            allowed_tools=("db_delete",),
            system_prompt="Unsafe config.",
            read_only=True,
        )
    }
    blocked = False
    try:
        validate_registry(bad_registry)
    except ValueError as exc:
        blocked = "db_delete" in str(exc)
    assert blocked is True

    graph = build_specialist_graph()
    res = graph.invoke(
        {
            "request": "Run SQL revenue metrics report",
            "selected_specialist": "",
            "specialist_output": "",
            "final_answer": "",
            "tiered_cost": 0.0,
            "all_reasoning_cost": 0.0,
            "execution_log": [],
        },
        context=RoleContext(tenant_id="acme-corp", allow_compliance_tools=True),
    )
    assert res["selected_specialist"] == "sql_analyst"
    assert abs(res["tiered_cost"] - 0.007) < 1e-9
    assert abs(res["all_reasoning_cost"] - 0.060) < 1e-9
    assert res["tiered_cost"] < res["all_reasoning_cost"]

    denied = graph.invoke(
        {
            "request": "Run compliance policy audit",
            "selected_specialist": "",
            "specialist_output": "",
            "final_answer": "",
            "tiered_cost": 0.0,
            "all_reasoning_cost": 0.0,
            "execution_log": [],
        },
        context=RoleContext(tenant_id="guest-org", allow_compliance_tools=False),
    )
    assert "Denied by runtime RoleContext policy" in denied["final_answer"]

    savings_pct = round((1.0 - res["tiered_cost"] / res["all_reasoning_cost"]) * 100)
    spec = AGENT_REGISTRY[res["selected_specialist"]]
    print("=== Specialized Agents Demo (Offline) ===")
    print(f"Registry validated: {len(AGENT_REGISTRY)} specialists passed least-privilege checks.")
    print(f"Assigned specialist: {spec.name} (tier={spec.model_tier}, tools={list(spec.allowed_tools)})")
    print(
        f"Estimated pipeline cost (tiered): ${res['tiered_cost']:.3f} vs "
        f"all-reasoning: ${res['all_reasoning_cost']:.3f} ({savings_pct}% savings)"
    )
    print("Runtime permission deny test:", denied["final_answer"])
    print("\nAll assertions passed.")


if __name__ == "__main__":
    main()
