# Notes — Dynamic Tool Selection

> Module: **06 — Tools & Tool Calling** | Lesson: **06 — Dynamic Tool Selection**

## 1. Introduction

Once an AI platform grows beyond ~10–15 tools, static binding (`llm.bind_tools(ALL_100_TOOLS)`) breaks down fast:
- **Cost & latency spike:** 100 tool JSON Schemas can easily consume 8,000–15,000 tokens on *every single turn*.
- **Accuracy drops:** Models struggle to pick cleanly when dozens of similar schemas crowd their context window.
- **Security risks:** Exposing `delete_user` or `issue_refund` to an unprivileged guest user widens the prompt-injection attack surface.

**Dynamic tool selection** trims the tool menu *per request, per user, and per workflow step*.

---

## 2. What Is the Concept?

Instead of binding a fixed global tool list once at startup, your model node (or `create_agent` middleware) computes `active_tools = select_tools(state, context)` right before invoking `llm.bind_tools(active_tools)`.

Three primary selection strategies dominate production systems:
1. **RBAC / Tenant Filtering:** Restrict tools by authenticated role, plan tier, or feature flag.
2. **Stage-Based Gating:** Show only tools legal for the current workflow phase (e.g., *triage* → *confirm* → *execute*).
3. **Query / Semantic Retrieval (RAG for Tools):** Retrieve the `top_k` tools most relevant to the user's latest message from a larger catalog.

---

## 3. Why It Is Important

- **Lower token usage & latency:** Binding 4 relevant tools instead of 60 cuts schema tokens by 90%+.
- **Higher precision:** Fewer distractors means cleaner arguments and fewer wrong-tool calls.
- **Least-privilege security:** A model cannot request a tool that was never bound to it—*and* pairing with execution-time validation gives defense-in-depth.
- **Scalable platforms:** Supports adding new integrations/MCP tools without degrading existing flows.

---

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **Tool Registry / Catalog** | Master metadata store holding each `BaseTool` plus tags, required roles, risk tier, and searchable text. |
| **RBAC Filtering** | Allowing only tools whose `required_roles` intersect the caller's verified roles. |
| **Stage Gating** | Enabling/disabling tools based on graph state (e.g., `stage == "approved"`). |
| **Tool Retrieval** | Ranking candidate tools against the user query via tags, BM25/keywords, or embeddings and keeping `top_k`. |
| **Defense-in-Depth** | Enforcing permissions both *before* the LLM sees schemas (hide unauthorized tools) *and* inside `wrap_tool_call` (block unauthorized execution). |
| **Dynamic `bind_tools()`** | Binding the per-turn filtered subset inside the `model` node (or middleware `wrap_model_call`). |

---

## 5. How It Works Internally

1. Incoming request supplies verified identity metadata (`user_role`) and conversation state (`messages`, `stage`).
2. `select_tools()` filters the full `ToolCatalog`:
   - **Step A (Hard security filter):** Remove any tool the caller's role or stage is unauthorized to invoke.
   - **Step B (Relevance filter):** Rank surviving tools against the latest `HumanMessage` and keep `top_k`.
3. The `model` node calls `llm.bind_tools(active_tools).invoke(state["messages"])`.
4. When the LLM emits a `tool_call`, `ToolNode` executes it—**and** its `wrap_tool_call` hook re-checks the caller's permission against the authoritative registry so even a hallucinated or spoofed tool name is blocked cleanly.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    REQ["Request:\n(messages, user_role, stage)"] --> REG["Full Tool Catalog\n(Metadata + Roles + Tags)"]
    REG --> F1["1. Hard Security Filter\n(RBAC + Stage Gate)"]
    F1 --> F2["2. Relevance Filter\n(Keyword / Embedding top_k)"]
    F2 --> BIND["Model Node:\nllm.bind_tools(active_tools)"]
    BIND --> TC{"tool_calls?"}
    TC -- "Yes" --> GUARD["ToolNode + wrap_tool_call\n(Re-verify RBAC!)"]
    GUARD --> BIND
    TC -- "No" --> END((END))
```

---

## 7. Important APIs, Classes, Methods & Parameters

### Inside a Custom `StateGraph`
- Call `base_llm.bind_tools(selected_tools)` dynamically inside the `model` node.
- Pass the full `ToolNode(all_tools, wrap_tool_call=rbac_guard)` so `ToolNode` can execute any legitimate call while `rbac_guard` re-enforces authorization from state/context.

### Inside `langchain.agents.create_agent` (`>=1.0.0`)
- Use agent **middleware** (`wrap_model_call`) to swap `request.tools` dynamically per call based on `request.runtime.context` or `request.state`—no manual `StateGraph` required.

### Registry Metadata Pattern
```python
@dataclass(frozen=True)
class ToolSpec:
    tool: BaseTool
    allowed_roles: frozenset[str]
    tags: frozenset[str]
    required_stage: str | None = None
```

---

## 8. Syntax & Code Explanations

```python
def select_tools(
    catalog: list[ToolSpec],
    *,
    user_role: str,
    query: str,
    top_k: int = 3,
) -> list[BaseTool]:
    # 1. Hard RBAC filter — never skip this step!
    authorized = [spec for spec in catalog if user_role in spec.allowed_roles]

    # 2. Lightweight lexical scoring (swap for embeddings in larger catalogs)
    tokens = set(query.lower().split())
    scored: list[tuple[int, ToolSpec]] = []
    for spec in authorized:
        text_tokens = set(spec.tool.description.lower().split()) | set(spec.tags)
        score = len(tokens & text_tokens)
        scored.append((score, spec))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [spec.tool for _, spec in scored[:top_k]]
```

Notice the ordering: **security filtering always runs *before* relevance ranking**. That guarantees an unauthorized tool can never sneak into the top-K just because it matches keywords tightly.

---

## 9. Step-by-Step Implementation

1. Define a typed `ToolSpec` registry pairing every `BaseTool` with `allowed_roles`, `tags`, and optional `stage`.
2. Write `select_tools()` applying hard RBAC/stage filters first, then relevance ranking (`top_k`).
3. Keep an **always-on fallback set** (optional) like `search_help_docs` if no tool scores above zero.
4. Bind only `selected_tools` inside the `model` node via `base_llm.bind_tools(selected_tools)`.
5. Record which tool names were bound in state (optional) for telemetry and debugging.
6. Attach a `wrap_tool_call` authorization check on `ToolNode` as defense-in-depth.

---

## 10. Practical Examples

See [code/01_dynamic_tool_selection.py](./code/01_dynamic_tool_selection.py). It demonstrates:
- A 5-tool catalog with role tiers (`viewer`, `support`, `admin`) and domain tags.
- Dynamic `bind_tools()` inside a LangGraph `StateGraph` model node.
- Comparing the exact same prompt ("refund order and delete user") under `viewer` vs `admin` roles.
- Defense-in-depth `wrap_tool_call` check rejecting unauthorized calls even if emitted directly.
- Assertions verifying unauthorized schemas are never bound and never executed.

---

## 11. Expected Output

> **Illustrative Output:** `langgraph` and `langchain` are not preinstalled in this audit environment. Running `python 06-tools-and-tool-calling/06-dynamic-tool-selection/code/01_dynamic_tool_selection.py` with `langgraph>=1.0.0` and `langchain>=1.0.0` produces:

```text
=== Run 1: Role='viewer' ===
Bound tools: ['orders_get_status', 'faq_search']
Final response: Only authorized read-only tools were available for role 'viewer': orders_get_status -> Order ORD-101 is shipped.

=== Run 2: Role='admin' ===
Bound tools: ['orders_issue_refund', 'admin_delete_user', 'orders_get_status']
Tool executed: orders_issue_refund -> Refund issued for ORD-101.
Final response: Completed admin action: Refund issued for ORD-101.

=== Defense-in-Depth Test ===
Direct unauthorized ToolNode call blocked: Access denied: role 'viewer' cannot execute 'admin_delete_user'.
All assertions passed!
```

---

## 12. Real-World Applications

- **Multi-role enterprise copilots:** Guests get FAQ search; support reps get ticket/refund tools; admins get account management.
- **Large MCP tool ecosystems:** Dynamically retrieve the top 5 relevant tools out of 150 MCP server endpoints.
- **Approval workflows:** Unlock mutating tools (`deploy_release`, `wire_transfer`) only once `state["approved"] == True`.
- **Plan-tiered SaaS products:** Expose advanced analytics tools only to Pro/Enterprise tenants.

---

## 13. Advantages & Limitations

### Advantages
- Dramatic token and latency savings on large catalogs.
- Higher tool-selection accuracy by removing distractors.
- Strong least-privilege security posture.

### Limitations
- **Recall risk:** If your retriever misses the right tool in `top_k`, the LLM literally cannot call it.
- **Cache friendliness:** Changing tool schemas on every turn can reduce provider-side prompt prefix caching hits.
- **Extra complexity:** Requires maintaining accurate tags, roles, and retrieval evaluations.

---

## 14. Common Mistakes & Troubleshooting

1. **Relying only on prompt instructions for security:** Saying *"Do not call `admin_delete_user` for non-admins"* is trivially bypassed by prompt injection. Always hide the tool schema AND block it at execution time.
2. **Ranking before filtering:** Running `top_k` similarity first and filtering unauthorized tools afterward can leave you with 0 tools even when authorized tools existed.
3. **Dropping `tool_node` awareness of valid tools:** If `ToolNode` doesn't hold all possible authorized tools (or isn't dynamically scoped), a valid selected tool fails with "invalid tool name".
4. **Too-aggressive `top_k=1`:** With `top_k=1`, one imperfect retrieval match breaks the task. Usually `top_k=4..8` balances recall and token efficiency.
5. **Forgetting multi-turn tool continuity:** If Turn 1 called `orders_get_status` and Turn 2 asks a follow-up, consider pinning previously used tools or keeping them retrievable.

---

## 15. Best Practices

- **Filter security first, rank relevance second.**
- Always pair dynamic binding with execution-time enforcement (`wrap_tool_call`).
- Use `top_k` between **4 and 8** for general tool retrieval; monitor recall with offline evals.
- Log `bound_tool_names` in traces so you can immediately spot retrieval misses during debugging.
- Group tools by coarse category (e.g., *billing*, *shipping*) to preserve prompt-cache stability when possible.

---

## 16. Comparison with Related Concepts

| Strategy | Token Efficiency | Security | Maintenance | Best For |
| :--- | :--- | :--- | :--- | :--- |
| **Static `bind_tools(all)`** | Poor at scale | Weak (all exposed) | Minimal | Small single-role apps (≤10 tools) |
| **RBAC-filtered `bind_tools`** | Medium–High | Strong | Low | Multi-role SaaS apps |
| **Retrieval-based (`top_k`)** | Very High | Strong (if RBAC runs first) | Medium | Large catalogs / MCP ecosystems (20–500 tools) |
| **Multi-agent delegation** | High (each agent owns few tools) | Strong | Medium–High | Distinct domains with specialized prompts |

---

## 17. Key Takeaways

- Dynamic tool selection reduces token cost, improves accuracy, and enforces least privilege.
- Always run **RBAC/stage filtering before relevance ranking**.
- Never trust hiding schemas alone—enforce authorization again at execution time (`wrap_tool_call`).
- Measure retrieval recall explicitly so necessary tools aren't accidentally filtered out.

---

## 18. Interview Questions & Answers

**Q1: Why is prompt-only access control ("don't call admin tools") unsafe compared to dynamic tool binding?**
> **A:** Prompt instructions are advisory and vulnerable to jailbreaks or indirect prompt injection. If an admin tool is omitted from `bind_tools()`, the model cannot invoke it, and adding an execution-time check in `wrap_tool_call` guarantees unauthorized calls are rejected even under adversarial input.

**Q2: In what order should RBAC filtering and semantic tool retrieval run?**
> **A:** RBAC/permission filtering must always run *first*, followed by relevance ranking (`top_k`). Otherwise, unauthorized tools can crowd out authorized ones in the top-K slots and return zero usable tools.

**Q3: What is the main trade-off of aggressive dynamic tool filtering (e.g., `top_k=1` or `2`)?**
> **A:** You minimize input tokens, but you risk *retrieval misses*—if the retriever doesn't surface the right tool, the LLM has no way to invoke it. Also, constantly changing the exact bound tool list reduces prompt-cache reuse across turns.

**Q4: Why combine dynamic `bind_tools()` with an execution-time guard in `ToolNode`?**
> **A:** That is **defense-in-depth**: dynamic binding prevents the model from seeing or trying unauthorized tools (saving tokens and stopping accidental calls), while `wrap_tool_call` guarantees that even if a bug or stale state emits an unauthorized call, it is deterministically blocked.

**Q5: How do you handle dynamic tool binding when using `langchain.agents.create_agent` (`>=1.0.0`)?**
> **A:** Use a `wrap_model_call` middleware hook that inspects `runtime.context` / `state` and overrides the tools list passed to each model invocation.

---

## 19. Official Documentation & References

- [LangChain Tools Guide](https://docs.langchain.com/oss/python/langchain/tools)
- [LangChain Agents Guide](https://docs.langchain.com/oss/python/langchain/agents)
- [LangGraph Graph API Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
