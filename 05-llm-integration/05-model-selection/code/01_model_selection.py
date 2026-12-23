"""05 — Model Selection (LangGraph >=1.0.0, LangChain >=1.0.0).

Demonstrates capability-, cost-, and latency-aware model routing in LangGraph:
  - Centralized `MODEL_REGISTRY` with pricing metadata
  - Complexity-based routing across `fast`, `balanced`, and `reasoning` tiers
  - Allowlisted `RunnableConfig["configurable"]["model_tier"]` overrides
  - Automatic escalation from `fast` -> `reasoning` on low confidence
  - Cost comparison against an all-reasoning baseline

Runs offline by default using deterministic mock chat models.
To plug in real providers via `init_chat_model`:

    from langchain.chat_models import init_chat_model
    fast_llm = init_chat_model("openai:gpt-4o-mini", temperature=0.0)
    reasoning_llm = init_chat_model("openai:o4-mini")
    # Or enable runtime switching:
    dynamic_llm = init_chat_model(
        "openai:gpt-4o-mini",
        configurable_fields=("model", "model_provider", "temperature"),
        config_prefix="llm",
    )
"""

from __future__ import annotations

from dataclasses import dataclass
import operator
from typing import Annotated, Any, Literal
from typing_extensions import TypedDict

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph


ModelTier = Literal["fast", "balanced", "reasoning"]
ALLOWED_TIERS: frozenset[str] = frozenset({"fast", "balanced", "reasoning"})


@dataclass(frozen=True)
class ModelSpec:
    """Declarative specification & pricing (USD per 1M tokens) for a tier."""

    tier: ModelTier
    provider_model: str
    input_per_1m: float
    output_per_1m: float


MODEL_SPECS: dict[ModelTier, ModelSpec] = {
    "fast": ModelSpec("fast", "mock:mini-fast", 0.15, 0.60),
    "balanced": ModelSpec("balanced", "mock:standard-bal", 1.00, 4.00),
    "reasoning": ModelSpec("reasoning", "mock:frontier-reason", 5.00, 20.00),
}


def compute_cost(tier: ModelTier, input_tokens: int, output_tokens: int) -> float:
    """Compute estimated USD cost using differential input/output rates."""
    spec = MODEL_SPECS[tier]
    return (
        (input_tokens / 1_000_000) * spec.input_per_1m
        + (output_tokens / 1_000_000) * spec.output_per_1m
    )


class TieredMockChatModel(BaseChatModel):
    """Offline mock model returning deterministic confidence & token usage."""

    tier: ModelTier = "fast"

    @property
    def _llm_type(self) -> str:
        return f"tiered-mock-{self.tier}"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        query = str(messages[-1].content).lower() if messages else ""
        # Fast model flags ambiguous queries with lower confidence to test escalation.
        if self.tier == "fast" and "ambiguous" in query:
            confidence = 0.52
            content = "Initial quick guess (low confidence)."
        else:
            confidence = 0.93
            content = f"[{self.tier}] Resolved query using {MODEL_SPECS[self.tier].provider_model}."

        in_tokens = max(20, len(query.split()) * 4)
        out_tokens = 25 if self.tier != "reasoning" else 45
        msg = AIMessage(
            content=content,
            usage_metadata={
                "input_tokens": in_tokens,
                "output_tokens": out_tokens,
                "total_tokens": in_tokens + out_tokens,
            },
            response_metadata={
                "model_name": MODEL_SPECS[self.tier].provider_model,
                "confidence": confidence,
                "finish_reason": "stop",
            },
        )
        return ChatResult(generations=[ChatGeneration(message=msg)])


class SelectionState(TypedDict):
    """Graph state recording selected tier, escalation, and spend history."""

    query: str
    selected_tier: ModelTier
    escalated: bool
    answer: str
    calls: Annotated[list[dict[str, Any]], operator.add]
    total_cost_usd: float


def build_selection_graph(registry: dict[ModelTier, BaseChatModel]):
    """Build a graph supporting complexity routing, overrides & escalation."""

    def select_tier_node(state: SelectionState, config: RunnableConfig) -> dict[str, Any]:
        configurable = config.get("configurable", {}) or {}
        if "model_tier" in configurable:
            override = configurable["model_tier"]
            if override not in ALLOWED_TIERS:
                raise ValueError(
                    f"Disallowed model_tier override '{override}'. "
                    f"Allowed: {sorted(ALLOWED_TIERS)}"
                )
            return {"selected_tier": override}

        q = state["query"].lower()
        if any(kw in q for kw in ("architect", "proof", "debug race condition")):
            tier: ModelTier = "reasoning"
        elif any(kw in q for kw in ("summarize", "draft", "compare")):
            tier = "balanced"
        else:
            tier = "fast"
        return {"selected_tier": tier}

    def run_tier(tier: ModelTier, query: str) -> tuple[str, dict[str, Any], float]:
        resp = registry[tier].invoke([HumanMessage(content=query)])
        usage = resp.usage_metadata or {}
        in_t = usage.get("input_tokens", 0)
        out_t = usage.get("output_tokens", 0)
        cost = compute_cost(tier, in_t, out_t)
        conf = float(resp.response_metadata.get("confidence", 1.0))
        record = {
            "tier": tier,
            "input_tokens": in_t,
            "output_tokens": out_t,
            "confidence": conf,
            "cost_usd": cost,
        }
        return str(resp.content), record, conf

    def invoke_selected_node(state: SelectionState) -> dict[str, Any]:
        tier = state["selected_tier"]
        text, record, conf = run_tier(tier, state["query"])
        should_escalate = tier == "fast" and conf < 0.70
        return {
            "answer": text,
            "calls": [record],
            "escalated": should_escalate,
            "total_cost_usd": record["cost_usd"],
        }

    def route_after_invoke(
        state: SelectionState,
    ) -> Literal["escalate", "done"]:
        return "escalate" if state["escalated"] else "done"

    def escalate_reasoning_node(state: SelectionState) -> dict[str, Any]:
        text, record, _ = run_tier("reasoning", state["query"])
        return {
            "answer": text,
            "calls": [record],
            "total_cost_usd": state["total_cost_usd"] + record["cost_usd"],
        }

    builder = StateGraph(SelectionState)
    builder.add_node("select_tier", select_tier_node)
    builder.add_node("invoke_selected", invoke_selected_node)
    builder.add_node("escalate_reasoning", escalate_reasoning_node)

    builder.add_edge(START, "select_tier")
    builder.add_edge("select_tier", "invoke_selected")
    builder.add_conditional_edges(
        "invoke_selected",
        route_after_invoke,
        {"escalate": "escalate_reasoning", "done": END},
    )
    builder.add_edge("escalate_reasoning", END)
    return builder.compile()


def main() -> None:
    """Demonstrate tiered routing, escalation, allowlist checks & savings."""
    registry: dict[ModelTier, BaseChatModel] = {
        "fast": TieredMockChatModel(tier="fast"),
        "balanced": TieredMockChatModel(tier="balanced"),
        "reasoning": TieredMockChatModel(tier="reasoning"),
    }
    app = build_selection_graph(registry)

    workloads = [
        ("What is a LangGraph edge?", {}, "fast", False),
        ("Summarize this sprint retrospective.", {}, "balanced", False),
        ("Architect a multi-region agent queue.", {}, "reasoning", False),
        ("Ambiguous billing discrepancy question.", {}, "fast", True),
        ("What is a LangGraph edge?", {"configurable": {"model_tier": "balanced"}}, "balanced", False),
    ]

    total_tiered = 0.0
    baseline_reasoning = 0.0

    print("=== Model Selection Offline Demo ===")
    for query, cfg, expected_tier, expected_esc in workloads:
        out = app.invoke(
            {
                "query": query,
                "selected_tier": "fast",
                "escalated": False,
                "answer": "",
                "calls": [],
                "total_cost_usd": 0.0,
            },
            config=cfg,
        )
        assert out["selected_tier"] == expected_tier
        assert out["escalated"] is expected_esc
        total_tiered += out["total_cost_usd"]
        baseline_reasoning += compute_cost("reasoning", 24, 45)
        print(
            f"- tier={out['selected_tier']:<9} escalated={str(out['escalated']):<5} "
            f"calls={len(out['calls'])} cost=${out['total_cost_usd']:.6f}"
        )

    # Confirm invalid runtime override is rejected
    blocked = False
    try:
        app.invoke(
            {
                "query": "Hello",
                "selected_tier": "fast",
                "escalated": False,
                "answer": "",
                "calls": [],
                "total_cost_usd": 0.0,
            },
            config={"configurable": {"model_tier": "unauthorized-mega-model"}},
        )
    except ValueError:
        blocked = True
    assert blocked is True

    savings_pct = (1 - total_tiered / baseline_reasoning) * 100
    assert total_tiered < baseline_reasoning
    print(f"Tiered total=${total_tiered:.6f} vs all-reasoning=${baseline_reasoning:.6f} (saved {savings_pct:.1f}%)")
    print("All assertions passed!")


if __name__ == "__main__":
    main()
