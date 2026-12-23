"""08 — Error Handling (LangGraph >=1.0.0, LangChain >=1.0.0).

Demonstrates layered resilience inside LangGraph LLM workflows:
  - Separating retryable transient errors (429/503/timeout) from permanent (401/400)
  - Node-level `RetryPolicy` with exponential backoff
  - Cross-model failover with `model.with_fallbacks([backup])`
  - Graceful degradation without crashing or silently swallowing errors

Runs offline by default using fault-injecting mock chat models.
To use live providers instead:

    from langchain.chat_models import init_chat_model
    # Set low SDK max_retries so RetryPolicy & fallbacks don't multiply calls!
    primary = init_chat_model("openai:gpt-4o-mini", timeout=20, max_retries=0)
    backup = init_chat_model("google_genai:gemini-2.5-flash", timeout=20, max_retries=0)
    resilient = primary.with_fallbacks([backup])
"""

from __future__ import annotations

from typing import Any
from typing_extensions import TypedDict

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy
from pydantic import PrivateAttr


class TransientRateLimitError(RuntimeError):
    """Simulated retryable HTTP 429 / 503 error."""


class PermanentAuthError(PermissionError):
    """Simulated non-retryable HTTP 401 authentication error."""


class FaultInjectingMockModel(BaseChatModel):
    """Offline mock model that raises scripted failures before succeeding."""

    provider_label: str = "primary"
    fail_mode: str = "none"  # "none" | "transient_once" | "always_transient" | "auth"
    _calls: int = PrivateAttr(default=0)

    @property
    def call_count(self) -> int:
        return self._calls

    @property
    def _llm_type(self) -> str:
        return f"fault-injecting-{self.provider_label}"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        self._calls += 1
        if self.fail_mode == "auth":
            raise PermanentAuthError("HTTP 401: Invalid API key.")
        if self.fail_mode == "always_transient":
            raise TransientRateLimitError(f"{self.provider_label}: HTTP 429 rate limited.")
        if self.fail_mode == "transient_once" and self._calls == 1:
            raise TransientRateLimitError(f"{self.provider_label}: transient HTTP 503.")

        prompt = str(messages[-1].content) if messages else ""
        msg = AIMessage(
            content=f"[{self.provider_label}] Answered cleanly: {prompt}",
            response_metadata={
                "provider": self.provider_label,
                "attempts": self._calls,
                "finish_reason": "stop",
            },
        )
        return ChatResult(generations=[ChatGeneration(message=msg)])


class ResilientState(TypedDict):
    """Graph state capturing response, failover, and error diagnostics."""

    prompt: str
    answer: str
    provider_used: str
    fallback_used: bool
    error_type: str
    error_message: str


def build_resilient_graph(
    primary_model: BaseChatModel,
    backup_model: BaseChatModel,
    *,
    use_fallback: bool = True,
):
    """Build a graph combining RetryPolicy, optional fallbacks & safe errors."""
    model = (
        primary_model.with_fallbacks(
            [backup_model],
            exceptions_to_handle=(TransientRateLimitError, TimeoutError),
        )
        if use_fallback
        else primary_model
    )

    # Pure LLM node: safe to retry because it performs NO external side effects.
    def llm_node(state: ResilientState) -> dict[str, Any]:
        try:
            reply = model.invoke([HumanMessage(content=state["prompt"])])
        except PermanentAuthError as exc:
            # Fail fast: convert exception to serializable diagnostics.
            return {
                "answer": "Service temporarily unavailable (configuration error logged).",
                "provider_used": "none",
                "fallback_used": False,
                "error_type": type(exc).__name__,
                "error_message": str(exc),
            }
        used = str(reply.response_metadata.get("provider", "unknown"))
        return {
            "answer": str(reply.content),
            "provider_used": used,
            "fallback_used": used == "backup",
            "error_type": "",
            "error_message": "",
        }

    retry_policy = RetryPolicy(
        initial_interval=0.01,
        backoff_factor=2.0,
        max_attempts=3,
        jitter=False,
        # PermanentAuthError is intentionally excluded so it NEVER retries.
        retry_on=(TransientRateLimitError, TimeoutError),
    )

    builder = StateGraph(ResilientState)
    builder.add_node("llm", llm_node, retry_policy=retry_policy)
    builder.add_edge(START, "llm")
    builder.add_edge("llm", END)
    return builder.compile()


def main() -> None:
    """Test transient retry, cross-provider fallback & permanent fail-fast."""
    print("=== Error Handling Offline Demo ===")

    # Case 1: Transient blip once -> RetryPolicy recovers on attempt 2 (no fallback needed)
    p1 = FaultInjectingMockModel(provider_label="primary", fail_mode="transient_once")
    b1 = FaultInjectingMockModel(provider_label="backup", fail_mode="none")
    app1 = build_resilient_graph(p1, b1, use_fallback=False)
    out1 = app1.invoke(
        {
            "prompt": "Ping",
            "answer": "",
            "provider_used": "",
            "fallback_used": False,
            "error_type": "",
            "error_message": "",
        }
    )
    assert out1["provider_used"] == "primary"
    assert p1.call_count == 2 and b1.call_count == 0
    print(f"Case 1 (transient 1x) : provider={out1['provider_used']} calls={p1.call_count}")

    # Case 2: Primary down with 429 -> with_fallbacks routes to backup
    p2 = FaultInjectingMockModel(provider_label="primary", fail_mode="always_transient")
    b2 = FaultInjectingMockModel(provider_label="backup", fail_mode="none")
    app2 = build_resilient_graph(p2, b2, use_fallback=True)
    out2 = app2.invoke(
        {
            "prompt": "Summarize status",
            "answer": "",
            "provider_used": "",
            "fallback_used": False,
            "error_type": "",
            "error_message": "",
        }
    )
    assert out2["provider_used"] == "backup"
    assert out2["fallback_used"] is True
    assert p2.call_count == 1 and b2.call_count == 1
    print(f"Case 2 (primary down) : provider={out2['provider_used']} fallback={out2['fallback_used']}")

    # Case 3: Permanent HTTP 401 -> fails fast in 1 attempt with graceful degradation
    p3 = FaultInjectingMockModel(provider_label="primary", fail_mode="auth")
    b3 = FaultInjectingMockModel(provider_label="backup", fail_mode="none")
    app3 = build_resilient_graph(p3, b3, use_fallback=True)
    out3 = app3.invoke(
        {
            "prompt": "Hello",
            "answer": "",
            "provider_used": "",
            "fallback_used": False,
            "error_type": "",
            "error_message": "",
        }
    )
    assert out3["error_type"] == "PermanentAuthError"
    assert p3.call_count == 1 and b3.call_count == 0
    print(f"Case 3 (auth error)   : error={out3['error_type']} attempts={p3.call_count}")
    print("All assertions passed!")


if __name__ == "__main__":
    main()
