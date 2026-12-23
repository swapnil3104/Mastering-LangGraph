"""07.01 — OpenAI Provider Example (LangGraph >=1.0.0, LangChain >=1.0.0).

Demonstrates OpenAI-specific integration patterns inside LangGraph:
  - Reasoning vs standard model parameter guards
  - Reading `input_token_details["cache_read"]` for prompt-cache accounting
  - Keeping graph nodes decoupled via `BaseChatModel`

Runs offline by default using a deterministic mock OpenAI chat model.
To run live (requires `pip install langchain-openai` and `OPENAI_API_KEY`):

    from langchain.chat_models import init_chat_model
    model = init_chat_model(
        "openai:gpt-4o-mini",
        temperature=0.0,
        timeout=30,
        max_retries=1,
        stream_usage=True,
    )
"""

from __future__ import annotations

from typing import Any
from typing_extensions import TypedDict

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langgraph.graph import END, START, StateGraph


def build_openai_kwargs(model_name: str, temperature: float = 0.0) -> dict[str, Any]:
    """Build safe kwargs respecting OpenAI reasoning-model constraints."""
    kwargs: dict[str, Any] = {
        "model": f"openai:{model_name}",
        "timeout": 30,
        "max_retries": 1,
        "stream_usage": True,
    }
    # Reasoning-series models generally disallow custom temperature settings.
    if not model_name.startswith(("o1", "o3", "o4")):
        kwargs["temperature"] = temperature
    return kwargs


class MockOpenAIChatModel(BaseChatModel):
    """Offline mock emitting OpenAI-shaped usage_metadata with cache_read."""

    model_name: str = "gpt-4o-mini"

    @property
    def _llm_type(self) -> str:
        return "mock-openai-chat"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        ai_msg = AIMessage(
            content="OpenAI ChatOpenAI supports strict JSON schemas and automatic prompt caching.",
            usage_metadata={
                "input_tokens": 120,
                "output_tokens": 18,
                "total_tokens": 138,
                "input_token_details": {"cache_read": 80},
                "output_token_details": {"reasoning": 0},
            },
            response_metadata={
                "model_name": self.model_name,
                "finish_reason": "stop",
            },
        )
        return ChatResult(generations=[ChatGeneration(message=ai_msg)])


class OpenAIDemoState(TypedDict):
    """State tracking OpenAI response & prompt-cache hit ratio."""

    prompt: str
    reply: str
    input_tokens: int
    cache_read_tokens: int
    cache_hit_ratio: float


def build_openai_graph(model: BaseChatModel):
    """Compile a minimal LangGraph node reading OpenAI cache telemetry."""

    def openai_node(state: OpenAIDemoState) -> dict[str, Any]:
        msg = model.invoke(
            [
                SystemMessage(content="Static prefix kept first for cache hits."),
                HumanMessage(content=state["prompt"]),
            ]
        )
        usage = msg.usage_metadata or {}
        in_tok = int(usage.get("input_tokens", 0))
        cached = int((usage.get("input_token_details") or {}).get("cache_read", 0))
        ratio = (cached / in_tok) if in_tok else 0.0
        return {
            "reply": str(msg.content),
            "input_tokens": in_tok,
            "cache_read_tokens": cached,
            "cache_hit_ratio": ratio,
        }

    builder = StateGraph(OpenAIDemoState)
    builder.add_node("openai", openai_node)
    builder.add_edge(START, "openai")
    builder.add_edge("openai", END)
    return builder.compile()


def main() -> None:
    """Verify parameter guards and normalized cache-token reporting offline."""
    std_kwargs = build_openai_kwargs("gpt-4o-mini", temperature=0.0)
    reason_kwargs = build_openai_kwargs("o4-mini", temperature=0.0)
    assert "temperature" in std_kwargs
    assert "temperature" not in reason_kwargs

    app = build_openai_graph(MockOpenAIChatModel())
    out = app.invoke(
        {
            "prompt": "Summarize OpenAI integration best practices.",
            "reply": "",
            "input_tokens": 0,
            "cache_read_tokens": 0,
            "cache_hit_ratio": 0.0,
        }
    )
    assert out["input_tokens"] == 120
    assert out["cache_read_tokens"] == 80
    assert abs(out["cache_hit_ratio"] - (80 / 120)) < 1e-6

    print("=== OpenAI Integration Offline Demo ===")
    print(f"Standard kwargs keys : {sorted(std_kwargs.keys())}")
    print(f"Reasoning kwargs keys: {sorted(reason_kwargs.keys())}")
    print(f"Cache hit ratio      : {out['cache_hit_ratio']:.1%} ({out['cache_read_tokens']}/{out['input_tokens']})")
    print(f"Reply                : {out['reply']}")
    print("All assertions passed!")


if __name__ == "__main__":
    main()
