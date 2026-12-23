"""Lesson 02 — Creating Custom Tools (Offline Runnable Example).

Demonstrates:
1. ``@tool(args_schema=...)`` with strict Pydantic v2 validation.
2. ``StructuredTool.from_function()`` wrapping an existing Python function.
3. ``InjectedToolArg`` hiding sensitive/tenant parameters from the LLM schema.
4. ``InjectedState`` and ``ToolRuntime`` hidden-schema verification (LangGraph >= 1.0).
5. ``response_format="content_and_artifact"`` returning concise LLM content + raw artifact.

Requires: ``langgraph>=1.0.0``, ``langchain>=1.0.0``, ``pydantic>=2.0.0``.
Runs completely offline with zero API keys or network access.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from langchain_core.messages import ToolMessage
from langchain_core.tools import InjectedToolArg, StructuredTool, tool
from langgraph.prebuilt import InjectedState, ToolRuntime
from pydantic import BaseModel, Field, ValidationError


# 1. @tool with explicit Pydantic args_schema validation
class OrderQuoteInput(BaseModel):
    sku: str = Field(
        pattern=r"^[A-Z]+-[A-Z]+$",
        description="Product SKU formatted like 'PRO-PLAN' or 'TEAM-SEAT'.",
    )
    quantity: int = Field(ge=1, le=50, description="Number of units to quote (1 to 50).")
    tier: Literal["standard", "enterprise"] = Field(
        default="standard",
        description="Pricing tier; enterprise applies a 15% volume discount.",
    )


@tool(args_schema=OrderQuoteInput)
def calculate_order_quote(
    sku: str,
    quantity: int,
    tier: Literal["standard", "enterprise"] = "standard",
) -> str:
    """Calculate a deterministic price quote for a supported software SKU."""
    unit_prices = {"PRO-PLAN": 49.0, "TEAM-SEAT": 29.0}
    if sku not in unit_prices:
        return f"Unknown SKU: {sku}. Supported SKUs: {sorted(unit_prices)}"
    subtotal = unit_prices[sku] * quantity
    total = subtotal * 0.85 if tier == "enterprise" else subtotal
    return f"Quoted {quantity}x '{sku}' (total: ${total:.2f}, tier: {tier})"


# 2. StructuredTool.from_function() wrapping an existing helper
def _raw_bmi_estimate(weight_kg: float, height_m: float) -> str:
    bmi = weight_kg / (height_m**2)
    if bmi < 18.5:
        label = "Underweight"
    elif bmi < 25.0:
        label = "Normal"
    elif bmi < 30.0:
        label = "Overweight"
    else:
        label = "Obese"
    return f"BMI estimate: {bmi:.2f} ({label})"


class BMIInput(BaseModel):
    weight_kg: float = Field(gt=0, le=400, description="Body weight in kilograms.")
    height_m: float = Field(gt=0.4, le=2.8, description="Height in meters.")


bmi_tool = StructuredTool.from_function(
    func=_raw_bmi_estimate,
    name="estimate_bmi",
    description="Compute BMI and category from weight (kg) and height (m).",
    args_schema=BMIInput,
)


# 3. InjectedToolArg — hide tenant_id from the LLM-facing schema
_TENANT_DOCS: dict[str, list[str]] = {
    "acme-corp": ["ACME refund policy v2", "ACME annual refund summary"],
    "beta-inc": ["Beta NDA template"],
}


@tool
def search_tenant_docs(
    query: str,
    tenant_id: Annotated[str, InjectedToolArg],
) -> str:
    """Search internal knowledge-base documents for the active tenant.

    Args:
        query: Search keyword or short phrase.
    """
    docs = _TENANT_DOCS.get(tenant_id, [])
    hits = [d for d in docs if query.lower() in d.lower()]
    return f"Tenant '{tenant_id}' docs matching '{query}': {len(hits)} hits"


# 4. content_and_artifact — concise summary for LLM, structured payload for app
@tool(response_format="content_and_artifact")
def get_quarterly_report(quarter: Literal["Q1", "Q2", "Q3", "Q4"]) -> tuple[str, dict[str, Any]]:
    """Fetch a quarterly revenue summary with detailed line-item rows as an artifact."""
    rows = [
        {"month": "Oct", "revenue": 3800.0},
        {"month": "Nov", "revenue": 4100.0},
        {"month": "Dec", "revenue": 4500.0},
    ]
    total = sum(r["revenue"] for r in rows)
    summary = f"Report for {quarter}: total revenue ${total:,.2f}"
    artifact = {"quarter": quarter, "total_revenue": total, "rows": rows}
    return summary, artifact


# 5. InjectedState & ToolRuntime (LangGraph >= 1.0 auto-injected parameters)
@tool
def get_recent_count(
    label: str,
    state: Annotated[dict[str, Any], InjectedState],
    runtime: ToolRuntime,
) -> str:
    """Count messages currently tracked in graph state for a diagnostic label."""
    msgs = state.get("messages", [])
    user_id = getattr(runtime, "context", {}).get("user_id", "unknown") if runtime else "unknown"
    return f"{label}: {len(msgs)} messages (user={user_id})"


def run_demo() -> None:
    """Verify validation, hidden injection schemas, and content+artifact returns."""
    # Pydantic args_schema validation (valid & invalid)
    print("=== Validated Order Quote ===")
    quote = calculate_order_quote.invoke({"sku": "PRO-PLAN", "quantity": 3})
    print(quote)
    assert quote == "Quoted 3x 'PRO-PLAN' (total: $147.00, tier: standard)"

    ent_quote = calculate_order_quote.invoke(
        {"sku": "PRO-PLAN", "quantity": 10, "tier": "enterprise"}
    )
    assert "$416.50" in ent_quote

    invalid_failed = False
    try:
        calculate_order_quote.invoke({"sku": "bad sku", "quantity": 999})
    except ValidationError:
        invalid_failed = True
    assert invalid_failed, "Expected Pydantic ValidationError for invalid SKU and quantity."

    # StructuredTool test
    print("\n=== StructuredTool Calculation ===")
    bmi_out = bmi_tool.invoke({"weight_kg": 70.0, "height_m": 1.75})
    print(bmi_out)
    assert "22.86" in bmi_out

    # InjectedToolArg schema exclusion & safe injection
    print("\n=== Hidden Parameter Check (InjectedToolArg) ===")
    llm_props = list(search_tenant_docs.tool_call_schema.model_json_schema()["properties"].keys())
    print(f"LLM-visible properties: {llm_props}")
    print(f"'tenant_id' hidden from LLM schema: {'tenant_id' not in llm_props}")
    assert "query" in llm_props
    assert "tenant_id" not in llm_props

    # Caller injects tenant_id safely from verified session context
    tenant_result = search_tenant_docs.invoke({"query": "refund", "tenant_id": "acme-corp"})
    other_result = search_tenant_docs.invoke({"query": "refund", "tenant_id": "beta-inc"})
    print(f"Result: {tenant_result}")
    assert "2 hits" in tenant_result
    assert "0 hits" in other_result

    # content_and_artifact verification via full ToolCall dict
    print("\n=== Content & Artifact Tool ===")
    tm = get_quarterly_report.invoke(
        {
            "name": "get_quarterly_report",
            "args": {"quarter": "Q4"},
            "id": "call_q4_1",
            "type": "tool_call",
        }
    )
    assert isinstance(tm, ToolMessage)
    print(f"ToolMessage.content: {tm.content!r}")
    print(f"ToolMessage.artifact keys: {list(tm.artifact.keys())}")
    assert tm.content == "Report for Q4: total revenue $12,400.00"
    assert tm.artifact["total_revenue"] == 12400.0

    # Verify InjectedState and ToolRuntime are both stripped from LLM-visible schema
    print("\n=== ToolRuntime / InjectedState Schema Check ===")
    rc_props = list(get_recent_count.tool_call_schema.model_json_schema()["properties"].keys())
    print(f"LLM-visible properties for get_recent_count: {rc_props}")
    assert rc_props == ["label"]
    assert "state" not in rc_props
    assert "runtime" not in rc_props

    print("All assertions passed!")


if __name__ == "__main__":
    run_demo()
