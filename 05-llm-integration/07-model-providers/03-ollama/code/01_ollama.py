"""07.03 — Ollama Local Provider Example (LangGraph >=1.0.0, LangChain >=1.0.0).

Demonstrates local Ollama integration patterns inside LangGraph:
  - Explicit `num_ctx`, `keep_alive`, and `base_url` config
  - Zero external API cost tracking (`api_cost_usd=0.0`)
  - Graceful handling when the local Ollama daemon is unreachable

Runs offline by default using a deterministic mock Ollama chat model.
To run live (requires local Ollama daemon + `ollama pull llama3.2` + `langchain-ollama`):

    from langchain_ollama import ChatOllama
    model = ChatOllama(
        model="llama3.2",
        base_url="http://localhost:11434",
        temperature=0.0,
        num_ctx=8192,
        keep_alive="10m",
    )
"""

from __future__ import annotations

from typing import Any
from typing_extensions import TypedDict

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langgraph.graph import END, START, StateGraph


def build_ollama_config(
    model_tag: str = "llama3.2",
    base_url: str = "http://localhost:11434",
    num_ctx: int = 8192,
    keep_alive: str = "10m",
) -> dict[str, Any]:
    """Return explicit local config avoiding tiny default num_ctx truncation."""
    return {
        "model": model_tag,
        "base_url": base_url,
        "temperature": 0.0,
        "num_ctx": num_ctx,
        "keep_alive": keep_alive,
    }


class MockOllamaChatModel(BaseChatModel):
    """Offline mock simulating a local Ollama model (or stopped daemon)."""

    model_name: str = "llama3.2"
    daemon_running: bool = True

    @property
    def _llm_type(self) -> str:
        return "mock-ollama-chat"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        if not self.daemon_running:
            raise ConnectionError("Could not connect to Ollama at http://localhost:11434.")
        prompt = str(messages[-1].content) if messages else ""
        msg = AIMessage(
            content=f"[local:{self.model_name}] Processed privately on-device: {prompt}",
            usage_metadata={"input_tokens": 22, "output_tokens": 20, "total_tokens": 42},
            response_metadata={
                "model_name": self.model_name,
                "local_only": True,
                "finish_reason": "stop",
            },
        )
        return ChatResult(generations=[ChatGeneration(message=msg)])


class OllamaState(TypedDict):
    """Graph state tracking local execution status and zero API billing."""

    prompt: str
    status: str
    answer: str
    total_tokens: int
    api_cost_usd: float


def build_ollama_graph(model: BaseChatModel):
    """Compile a privacy-preserving local LLM node with connection guard."""

    def local_node(state: OllamaState) -> dict[str, Any]:
        try:
            reply = model.invoke([HumanMessage(content=state["prompt"])])
        except ConnectionError as exc:
            return {
                "status": "ollama_unavailable",
                "answer": f"Local model unavailable ({exc}). Start daemon with `ollama serve`.",
                "total_tokens": 0,
                "api_cost_usd": 0.0,
            }
        usage = reply.usage_metadata or {}
        return {
            "status": "ok",
            "answer": str(reply.content),
            "total_tokens": int(usage.get("total_tokens", 0)),
            "api_cost_usd": 0.0,
        }

    builder = StateGraph(OllamaState)
    builder.add_node("local_llm", local_node)
    builder.add_edge(START, "local_llm")
    builder.add_edge("local_llm", END)
    return builder.compile()


def main() -> None:
    """Test warm local execution and graceful daemon-stopped error handling."""
    cfg = build_ollama_config()
    assert cfg["num_ctx"] == 8192 and cfg["keep_alive"] == "10m"

    # 1. Warm local daemon
    app_ok = build_ollama_graph(MockOllamaChatModel(daemon_running=True))
    out_ok = app_ok.invoke(
        {
            "prompt": "Redact customer notes locally.",
            "status": "",
            "answer": "",
            "total_tokens": 0,
            "api_cost_usd": 0.0,
        }
    )
    assert out_ok["status"] == "ok"
    assert out_ok["api_cost_usd"] == 0.0
    assert out_ok["total_tokens"] == 42

    # 2. Local daemon stopped -> graceful error, no external cloud leak
    app_down = build_ollama_graph(MockOllamaChatModel(daemon_running=False))
    out_down = app_down.invoke(
        {
            "prompt": "Redact customer notes locally.",
            "status": "",
            "answer": "",
            "total_tokens": 0,
            "api_cost_usd": 0.0,
        }
    )
    assert out_down["status"] == "ollama_unavailable"
    assert "ollama serve" in out_down["answer"]

    print("=== Ollama Integration Offline Demo ===")
    print(f"Config               : num_ctx={cfg['num_ctx']}, keep_alive={cfg['keep_alive']}")
    print(f"Case 1 (warm local)  : status={out_ok['status']}, tokens={out_ok['total_tokens']}, cost=${out_ok['api_cost_usd']:.2f}")
    print(f"Case 2 (daemon down) : status={out_down['status']}")
    print("All assertions passed!")


if __name__ == "__main__":
    main()
