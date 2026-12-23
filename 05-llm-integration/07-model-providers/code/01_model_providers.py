"""07 — Model Providers (LangGraph >=1.0.0, LangChain >=1.0.0).

Demonstrates running ONE unchanged LangGraph topology across multiple LLM
providers (OpenAI, Google Gemini, Ollama) via a thin adapter factory:
  - Vendor details stay isolated inside `build_provider_model(...)`
  - Graph nodes depend only on `BaseChatModel`
  - Telemetry uses normalized `AIMessage.usage_metadata`

Runs offline by default using deterministic simulated provider adapters.
To use live providers instead (with matching packages & env vars set):

    from langchain.chat_models import init_chat_model
    openai_llm = init_chat_model("openai:gpt-4o-mini", temperature=0.0)
    gemini_llm = init_chat_model("google_genai:gemini-2.5-flash", temperature=0.0)
    ollama_llm = init_chat_model("ollama:llama3.2", temperature=0.0)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal
from typing_extensions import TypedDict

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langgraph.graph import END, START, StateGraph


ProviderName = Literal["openai", "google_genai", "ollama"]


@dataclass(frozen=True)
class ProviderProfile:
    """Declarative capability metadata for each supported provider."""

    provider: ProviderName
    default_model: str
    install_package: str
    env_var: str | None
    local_only: bool


PROVIDER_PROFILES: dict[ProviderName, ProviderProfile] = {
    "openai": ProviderProfile("openai", "gpt-4o-mini", "langchain-openai", "OPENAI_API_KEY", False),
    "google_genai": ProviderProfile(
        "google_genai", "gemini-2.5-flash", "langchain-google-genai", "GOOGLE_API_KEY", False
    ),
    "ollama": ProviderProfile("ollama", "llama3.2", "langchain-ollama", None, True),
}


class SimulatedProviderModel(BaseChatModel):
    """Offline mock standing in for ChatOpenAI / ChatGoogleGenerativeAI / ChatOllama."""

    provider: ProviderName
    model_name: str

    @property
    def _llm_type(self) -> str:
        return f"simulated-{self.provider}"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        prompt = str(messages[-1].content) if messages else ""
        text = f"[{self.provider}:{self.model_name}] Normalized reply to: {prompt}"
        in_tok = max(8, sum(len(str(m.content).split()) for m in messages))
        out_tok = len(text.split())
        ai_msg = AIMessage(
            content=text,
            usage_metadata={
                "input_tokens": in_tok,
                "output_tokens": out_tok,
                "total_tokens": in_tok + out_tok,
            },
            response_metadata={
                "provider": self.provider,
                "model_name": self.model_name,
                "finish_reason": "stop",
            },
        )
        return ChatResult(generations=[ChatGeneration(message=ai_msg)])


def build_provider_model(provider: ProviderName) -> BaseChatModel:
    """Single factory isolating provider configuration from graph nodes."""
    profile = PROVIDER_PROFILES[provider]
    return SimulatedProviderModel(provider=profile.provider, model_name=profile.default_model)


class ProviderState(TypedDict):
    """Vendor-neutral graph state."""

    question: str
    answer: str
    provider_used: str
    model_used: str
    total_tokens: int


def build_portable_graph(model: BaseChatModel):
    """Compile a LangGraph node that knows NOTHING about the underlying vendor."""

    def answer_node(state: ProviderState) -> dict[str, Any]:
        reply = model.invoke(
            [
                SystemMessage(content="Answer clearly in one sentence."),
                HumanMessage(content=state["question"]),
            ]
        )
        usage = reply.usage_metadata or {}
        meta = reply.response_metadata or {}
        return {
            "answer": str(reply.content),
            "provider_used": str(meta.get("provider", "unknown")),
            "model_used": str(meta.get("model_name", "unknown")),
            "total_tokens": int(usage.get("total_tokens", 0)),
        }

    builder = StateGraph(ProviderState)
    builder.add_node("answer", answer_node)
    builder.add_edge(START, "answer")
    builder.add_edge("answer", END)
    return builder.compile()


def main() -> None:
    """Run identical graph across OpenAI, Google Gemini, and Ollama adapters."""
    print("=== Multi-Provider Adapter Offline Demo ===")
    for provider in ("openai", "google_genai", "ollama"):
        app = build_portable_graph(build_provider_model(provider))
        out = app.invoke(
            {
                "question": "What is a LangGraph StateGraph?",
                "answer": "",
                "provider_used": "",
                "model_used": "",
                "total_tokens": 0,
            }
        )
        assert out["provider_used"] == provider
        assert out["model_used"] == PROVIDER_PROFILES[provider].default_model
        assert out["total_tokens"] > 0
        print(
            f"- provider={out['provider_used']:<12} model={out['model_used']:<16} "
            f"tokens={out['total_tokens']}"
        )

    print("Same graph executed cleanly across all 3 providers!")
    print("All assertions passed!")


if __name__ == "__main__":
    main()
