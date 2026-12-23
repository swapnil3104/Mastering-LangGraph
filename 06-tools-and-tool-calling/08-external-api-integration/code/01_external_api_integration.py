"""Lesson 08 — External API Integration (Offline Runnable Example).

Demonstrates:
1. Layered external API client architecture with an injectable ``HttpTransport``.
2. Server-side auth header injection (secret token never exposed to LLM schema).
3. Explicit timeout enforcement and clean HTTP error translation (404, 429, 5xx).
4. Payload normalization via ``@tool(response_format="content_and_artifact")``.
5. Full offline execution inside a LangGraph ``StateGraph`` + ``ToolNode``.

Requires: ``langgraph>=1.0.0``, ``langchain>=1.0.0``, ``langchain-core>=1.0.0``.
Runs completely offline using an in-memory mock HTTP handler (no API keys/network).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Protocol, Sequence

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, AnyMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import Runnable
from langchain_core.tools import BaseTool, StructuredTool
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from pydantic import BaseModel, Field


@dataclass(frozen=True)
class MockResponse:
    """Minimal HTTP response container mirroring httpx/requests essentials."""

    status_code: int
    payload: dict[str, Any]
    headers: dict[str, str] = field(default_factory=dict)


class HttpTransport(Protocol):
    """Injectable HTTP transport protocol for zero-network unit testing."""

    def get(self, path: str, *, headers: dict[str, str], timeout: float) -> MockResponse: ...


class MockGitHubTransport:
    """Deterministic in-memory stand-in for the GitHub REST API."""

    def __init__(self) -> None:
        self.recorded_requests: list[dict[str, Any]] = []
        self._repos: dict[str, dict[str, Any]] = {
            "/repos/langchain-ai/langgraph": {
                "id": 674981192,
                "full_name": "langchain-ai/langgraph",
                "stargazers_count": 12345,
                "open_issues_count": 42,
                "default_branch": "main",
                "owner_avatar_url": "https://example.invalid/avatar.png",
                "permissions": {"pull": True, "push": False, "admin": False},
            }
        }

    def get(self, path: str, *, headers: dict[str, str], timeout: float) -> MockResponse:
        self.recorded_requests.append({"path": path, "headers": dict(headers), "timeout": timeout})

        if path == "/repos/acme/rate-limited":
            return MockResponse(
                status_code=429,
                payload={"message": "API rate limit exceeded"},
                headers={"Retry-After": "30"},
            )
        if path in self._repos:
            return MockResponse(status_code=200, payload=self._repos[path])
        return MockResponse(status_code=404, payload={"message": "Not Found"})


class GitHubRepoClient:
    """Hardened API client encapsulating auth headers, timeouts, and error translation."""

    def __init__(
        self,
        transport: HttpTransport,
        *,
        api_token: str,
        timeout_seconds: float = 5.0,
    ) -> None:
        self._transport = transport
        self._api_token = api_token
        self._timeout = timeout_seconds

    def fetch_repo_summary(self, owner: str, repo: str) -> tuple[str, dict[str, Any]]:
        """Fetch repo metadata and return (compact_llm_summary, raw_artifact)."""
        path = f"/repos/{owner.strip()}/{repo.strip()}"
        headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {self._api_token}",
        }
        resp = self._transport.get(path, headers=headers, timeout=self._timeout)

        if resp.status_code == 200:
            data = resp.payload
            summary = (
                f"{data['full_name']}: {data['stargazers_count']} stars, "
                f"{data['open_issues_count']} open issues, branch={data['default_branch']}"
            )
            return summary, data

        if resp.status_code == 404:
            return (
                f"Repository '{owner}/{repo}' was not found (HTTP 404).",
                {"status_code": 404, "owner": owner, "repo": repo},
            )

        if resp.status_code == 429:
            retry_after = resp.headers.get("Retry-After", "unknown")
            return (
                f"Rate limit exceeded (HTTP 429). Retry after {retry_after}s.",
                {"status_code": 429, "retry_after": retry_after},
            )

        return (
            f"Upstream GitHub error (HTTP {resp.status_code}).",
            {"status_code": resp.status_code},
        )


class RepoLookupInput(BaseModel):
    owner: str = Field(pattern=r"^[A-Za-z0-9_.-]+$", description="GitHub organization or username.")
    repo: str = Field(pattern=r"^[A-Za-z0-9_.-]+$", description="Repository name.")


def build_github_tool(client: GitHubRepoClient) -> BaseTool:
    """Wrap the API client inside a StructuredTool with content_and_artifact output."""
    return StructuredTool.from_function(
        func=client.fetch_repo_summary,
        name="github_get_repo_summary",
        description="Fetch a concise GitHub repository summary (stars, open issues, default branch).",
        args_schema=RepoLookupInput,
        response_format="content_and_artifact",
    )


class OfflineApiChatModel(BaseChatModel):
    """Deterministic fake chat model requesting the GitHub repo summary tool."""

    bound_tool_names: list[str] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "offline-api-fake-model"

    def bind_tools(
        self,
        tools: Sequence[dict[str, Any] | type[BaseModel] | Callable[..., Any] | BaseTool],
        *,
        tool_choice: str | None = None,
        **kwargs: Any,
    ) -> Runnable[Any, AIMessage]:
        names = [t.name for t in tools if isinstance(t, BaseTool)]
        return self.model_copy(update={"bound_tool_names": names})

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        last = messages[-1]
        if isinstance(last, ToolMessage):
            return ChatResult(
                generations=[
                    ChatGeneration(message=AIMessage(content=f"Repo summary -> {last.content}"))
                ]
            )

        return ChatResult(
            generations=[
                ChatGeneration(
                    message=AIMessage(
                        content="",
                        tool_calls=[
                            {
                                "name": "github_get_repo_summary",
                                "args": {"owner": "langchain-ai", "repo": "langgraph"},
                                "id": "call_gh_1",
                                "type": "tool_call",
                            }
                        ],
                    )
                )
            ]
        )


def run_demo() -> None:
    """Verify schema secret isolation, normalized StateGraph call, and HTTP error handling."""
    secret_token = "ghp_super_secret_demo_token"
    transport = MockGitHubTransport()
    client = GitHubRepoClient(transport, api_token=secret_token, timeout_seconds=5.0)
    gh_tool = build_github_tool(client)

    # 1. Confirm secret token & URL are NOT exposed in LLM schema.
    print("=== 1. Schema Security Check ===")
    props = list(gh_tool.tool_call_schema.model_json_schema()["properties"].keys())
    print(f"LLM-visible properties: {props}")
    print(f"Secret token leaked into schema? {'api_token' in props or 'url' in props}")
    assert props == ["owner", "repo"]

    # 2. Execute end-to-end inside a LangGraph StateGraph.
    print("\n=== 2. Normalized API Tool Inside StateGraph ===")
    bound = OfflineApiChatModel().bind_tools([gh_tool])

    def model_node(state: MessagesState) -> dict[str, list[AnyMessage]]:
        return {"messages": [bound.invoke(state["messages"])]}

    graph = StateGraph(MessagesState)
    graph.add_node("model", model_node)
    graph.add_node("tools", ToolNode([gh_tool]))
    graph.add_edge(START, "model")
    graph.add_conditional_edges("model", tools_condition)
    graph.add_edge("tools", "model")
    app = graph.compile()

    result = app.invoke({"messages": [HumanMessage(content="Summarize langchain-ai/langgraph.")]})
    tm = next(m for m in result["messages"] if isinstance(m, ToolMessage))
    print(f"ToolMessage.content: {tm.content!r}")
    print(f"ToolMessage.artifact keys: {list(tm.artifact.keys())}")
    print(f"Final AIMessage: {result['messages'][-1].content}")

    assert secret_token not in str(tm.content), "Secret token must never appear in ToolMessage.content!"
    assert "12345 stars" in str(tm.content)
    assert tm.artifact["id"] == 674981192
    assert transport.recorded_requests[0]["timeout"] == 5.0
    assert transport.recorded_requests[0]["headers"]["Authorization"] == f"Bearer {secret_token}"

    # 3. Verify 404 and 429 error translation offline.
    print("\n=== 3. HTTP Error Translation (404 / 429) ===")
    msg_404, meta_404 = client.fetch_repo_summary("acme", "missing")
    msg_429, meta_429 = client.fetch_repo_summary("acme", "rate-limited")
    print(f"404 result: {msg_404}")
    print(f"429 result: {msg_429}")
    assert meta_404["status_code"] == 404 and "not found" in msg_404.lower()
    assert meta_429["status_code"] == 429 and "Retry after 30s" in msg_429
    print("All assertions passed!")


if __name__ == "__main__":
    run_demo()
