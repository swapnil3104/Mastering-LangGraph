# 🎯 Specialized Agents in LangGraph

> **Module:** `10 — Multi-Agent Systems` | **Lesson:** `08 — Specialized Agents`  
> **Runtime Target:** `langgraph >= 1.0.0`, `langchain >= 1.0.0`, `python >= 3.11`  
> **Repository Path:** `10-multi-agent-systems/08-specialized-agents/notes.md`

---

## 1. Introduction

Splitting a monolith into 4 nodes that all share the *same* prompt, the *same* 20 tools, and the *same* expensive frontier model gives you coordination overhead with **none of the benefits**. Real multi-agent leverage comes from **genuine specialization**: narrow prompts, least-privilege toolsets, domain-tuned output schemas, and **cost-optimized model tiering**.

---

## 2. What Are Specialized Agents?

A **Specialized Agent** is a focused LangGraph actor configured with **five explicit axes of specialization**:

1. **Role & System Prompt:** One unambiguous mission, explicit constraints, and clear refusal/escalation boundaries.
2. **Scoped Toolset (Least Privilege):** Only the 2–5 tools required for that role (e.g., *read-only* SQL for Analyst, *no shell* for Writer).
3. **Model Tiering:** Fast/cheap model for classification and extraction; high-reasoning model for planning, coding, or audit synthesis.
4. **Structured Output Contract:** Typed output (`TypedDict` / Pydantic) matching the downstream consumer's exact needs.
5. **Runtime Configuration (`context_schema`):** Injecting role permissions, tenant scope, and feature flags dynamically via `Runtime[Ctx]`.

---

## 3. Why It Is Important

- **Higher Tool-Selection Accuracy:** Giving an agent 3 focused tools instead of 30 eliminates near-duplicate tool confusion.
- **Massive Cost Optimization:** Running 80% of triage/extraction/formatting turns on a small model tier cuts total spend by **5×–15×** without sacrificing final answer quality.
- **Defense-in-Depth Security:** Read-only roles physically lack destructive tools (e.g., `refund_payment` or `drop_table`), enforcing least privilege at the code layer, not just via prompt warnings.
- **Measurable Evals:** Each specialist can be benchmarked against its own golden dataset (e.g., SQL accuracy for Data Agent, citation faithfulness for Research Agent).

---

## 4. Core Concepts & Terminology

| Term | Meaning | LangGraph / LangChain Primitive |
| :--- | :--- | :--- |
| **Role Spec / Agent Card** | Declarative metadata defining role name, model tier, allowed tools, and output contract | Frozen `@dataclass AgentSpec` |
| **Least-Privilege Tool Scoping** | Restricting each agent's bound tools to the strict minimum | Passing role-filtered `tools=[...]` to `create_agent` |
| **Model Tiering** | Assigning small/fast/reasoning models per task complexity | Factory selecting model from `spec.model_tier` |
| **Capability Routing** | Dispatching requests to the specialist whose capabilities match the task | Matching `required_capabilities` against `AgentRegistry` |
| **Structured Output** | Enforcing deterministic typed outputs per role | `response_format=...` in `create_agent` or Pydantic schema |
| **Runtime Context** | Per-request permissions, budgets, and feature flags | `context_schema=RoleContext` + `Runtime[RoleContext]` |

---

## 5. How It Works Internally

A maintainable LangGraph application separates **agent declarations** from **graph wiring**:

1. **Registry (`AgentSpec`):** Define a declarative dictionary mapping specialist names → `{model_tier, allowed_tools, capabilities, system_prompt, read_only}`.
2. **Agent Factory (`build_specialist`):** Uses `from langchain.agents import create_agent` (v1) to assemble each specialist with *only* its whitelisted tools, system prompt, model tier, and optional middleware/guardrails.
3. **Runtime Permission Enforcement:** Inside sensitive nodes/tools, inspect `runtime.context` (`RoleContext`) to verify tenant scope or read-only flags *in Python code* — never trusting the LLM alone.
4. **Capability Matcher / Router:** Routes incoming tasks to the best specialist based on required capabilities and verifies the specialist's toolset satisfies safety constraints before invocation.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TB
    REQ["Incoming Task"] --> REG["Capability Router\n(Agent Registry + Policy)"]

    REG -->|"tier: fast\ntools: [classify]"| TRI["Triage Specialist\n(Small Model)"]
    REG -->|"tier: balanced\ntools: [sql_read, schema_get]"| SQL["SQL Analyst\n(Read-Only Tools)"]
    REG -->|"tier: reasoning\ntools: [policy_lookup, calc]"| AUD["Compliance Auditor\n(Reasoning Model)"]
    REG -->|"tier: fast\ntools: []"| WRI["Summary Writer\n(No External Tools)"]

    TRI --> OUT["Typed Role Output"]
    SQL --> OUT
    AUD --> OUT
    WRI --> OUT
```

---

## 7. Important APIs, Classes, Methods & Parameters

| API / Import | Role in Specialized Agents |
| :--- | :--- |
| `from langchain.agents import create_agent` | Current (`>= 1.0.0`) unified factory replacing deprecated `langgraph.prebuilt.create_react_agent`. |
| `create_agent(model=..., tools=[...], system_prompt=..., response_format=...)` | Configures per-role model tier, scoped toolset, prompt, and typed output schema. |
| `StateGraph(State, context_schema=RoleContext)` | Supplies immutable per-call permissions, budget tier, and tenant flags. |
| `from langgraph.runtime import Runtime` | Accesses `runtime.context` cleanly inside nodes/tools. |
| `from dataclasses import dataclass` | Clean declarative `AgentSpec` registry for roles, tools, and model tiers. |

---

## 8. Syntax & Code Explanations

### 8.1 Declarative `AgentSpec` Registry & Tiered Cost Model

```python
from dataclasses import dataclass
from typing import Literal

ModelTier = Literal["fast", "balanced", "reasoning"]

@dataclass(frozen=True)
class AgentSpec:
    name: str
    model_tier: ModelTier
    capabilities: tuple[str, ...]
    allowed_tools: tuple[str, ...]
    system_prompt: str
    read_only: bool = True

TIER_COST_PER_1K: dict[ModelTier, float] = {
    "fast": 0.001,
    "balanced": 0.005,
    "reasoning": 0.020,
}
```

### 8.2 Building Specialists with `create_agent` (`langchain >= 1.0.0`)

```python
from langchain.agents import create_agent

def build_llm_specialist(spec: AgentSpec, tool_map: dict[str, object], model_map: dict[ModelTier, object]):
    """Instantiate a least-privilege specialist from its declarative AgentSpec."""
    scoped_tools = [tool_map[name] for name in spec.allowed_tools]
    return create_agent(
        model=model_map[spec.model_tier],
        tools=scoped_tools,
        system_prompt=spec.system_prompt,
    )
```

**Why declarative specs shine:**
- You can **audit every agent's blast radius** in one file (e.g., *only `refund_executor` has `issue_refund`*).
- You can **unit-test capability routing and least-privilege policies** with zero LLM calls!

---

## 9. Step-by-Step Implementation

1. **Audit your task responsibilities** — split roles wherever prompts conflict, toolsets diverge, or risk levels differ (read-only vs. write).
2. **Define an `AgentSpec` registry** capturing `model_tier`, `capabilities`, `allowed_tools`, `read_only`, and focused `system_prompt`.
3. **Enforce least-privilege in code** — fail loudly at startup if a `read_only=True` agent requests a write tool.
4. **Tier models intentionally** — default to `fast`, upgrade to `balanced` / `reasoning` only where evals prove it boosts quality.
5. **Inject request-scoped permissions via `context_schema`** (`Runtime[RoleContext]`).
6. **Evaluate each specialist independently** on role-specific metrics before composing them into a larger team.

---

## 10. Practical Examples

See [code/01_specialized_agents.py](./code/01_specialized_agents.py) for a complete runnable offline example demonstrating:
- Declarative `AgentSpec` registry (`triage`, `sql_analyst`, `compliance_auditor`, `writer`).
- Least-privilege **startup policy validator** blocking write tools from `read_only=True` specialists.
- `context_schema` (`RoleContext`) enforcing per-tenant permission ceilings at runtime.
- Cost comparison showing **tiered routing savings** vs. sending every turn to a `reasoning` model.

---

## 11. Expected Output

Running `python 10-multi-agent-systems/08-specialized-agents/code/01_specialized_agents.py` with `langgraph >= 1.0.0` installed produces output similar to the following *(illustrative — `langgraph` is not preinstalled in this audit environment)*:

```text
=== Specialized Agents Demo (Offline) ===
Registry validated: 4 specialists passed least-privilege checks.
Assigned specialist: sql_analyst (tier=balanced, tools=['sql_read', 'schema_lookup'])
Estimated pipeline cost (tiered): $0.007 vs all-reasoning: $0.060 (88% savings)
Policy block test: rejected read_only agent 'writer' requesting write tool 'db_delete'

All assertions passed.
```

---

## 12. Real-World Applications

- **Enterprise BI Copilot:** Read-only `sql_analyst` (balanced model) + `chart_formatter` (fast model) + `exec_auditor` (reasoning model).
- **Security Operations:** Log Parser (fast) + Threat Hunter (reasoning) + Ticket Writer (fast, zero write tools to prod).
- **Multi-Lingual Content Studio:** Researcher (search tools) + Drafter (style prompt) + Fact-Checker (citation tool) + Localizer (glossary tool).
- **Banking Support:** Account Reader (`read_only=True`) separated strictly from Payment Executor (`read_only=False` + HITL approval).

---

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Dramatic **cost savings** via model tiering | Over-fragmenting into tiny agents adds excessive handoff overhead |
| Strong **least-privilege security** (code-enforced tool scopes) | Requires maintaining multiple prompts, schemas, and eval suites |
| Higher tool-selection accuracy with fewer tools per agent | Capability overlap causes routing ambiguity if specs are vague |

---

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| **Clone agents with identical tools/prompts** | Higher latency and cost with zero quality gain | Merge overlapping roles back into one strong specialist. |
| **Using prompt warnings instead of tool scoping** | Prompt injection triggers destructive write tool on read-only role | Remove write tools from the agent's `tools=[...]` list completely. |
| **Using frontier reasoning models for every node** | Huge latency and 10× unnecessary token bills | Benchmark `fast` / `balanced` tiers on extraction and routing steps. |
| **Forgetting `response_format` / structured output** | Downstream specialist misparses free-text output | Enforce typed schemas at specialist boundaries. |
| **Storing user role/permissions in mutable state** | Risk of accidental overwrite or checkpoint bloat | Keep immutable permissions in `context_schema` + `Runtime[Ctx]`. |

---

## 15. Best Practices

1. **Follow the Rule of 3–8 Tools** — if a specialist needs >8–10 tools, consider splitting by sub-domain.
2. **Enforce read-only vs. write separation** structurally via a startup policy validator.
3. **Name capabilities explicitly** (`("sql", "metrics")`, `("compliance", "policy")`) with zero accidental overlap.
4. **Track cost per role** (tier × tokens) in tracing so you know which specialist drives your bill.
5. **Maintain per-specialist golden evals** so prompt upgrades for `writer` never silently regress `sql_analyst`.

---

## 16. Comparison with Related Concepts

| Dimension | Generalist Single Agent | Specialized Agent Team |
| :--- | :--- | :--- |
| **Tools per Agent** | 15–50+ (high confusion) | 0–6 (high accuracy) |
| **Model Choice** | One expensive tier for everything | Right-sized tier per role |
| **Security Blast Radius** | Broad (all tools exposed) | Narrow (least privilege) |
| **Prompt Focus** | Conflicting multi-role rules | Single clear mission |

---

## 17. Key Takeaways

- Specialization is what makes multi-agent systems **better, safer, and cheaper** than monoliths — not merely splitting nodes.
- Define agents declaratively via **`AgentSpec`**, validate least-privilege tool rules at startup, and instantiate LLM actors via **`langchain.agents.create_agent`**.
- Use **`context_schema` + `Runtime[Ctx]`** for immutable permissions and **model tiering** to cut costs dramatically.

---

## 18. Interview Questions & Answers

1. **Q: How do you decide whether to split one agent into two specialized agents?**  
   **A:** Split when you observe at least one concrete pressure: tool overload (>8–10 tools hurting selection accuracy), conflicting prompt instructions, different security boundaries (read-only vs. write), or clearly different model-tier requirements (cheap extraction vs. deep reasoning).

2. **Q: Why is removing a tool from `tools=[...]` strictly safer than writing "do not call delete_user" in the system prompt?**  
   **A:** System prompts are soft probabilistic instructions vulnerable to prompt injection and edge-case confusion. Omitting the tool from the agent's bound toolset enforces least privilege deterministically at the execution boundary.

3. **Q: How does model tiering work inside a LangGraph multi-agent system?**  
   **A:** Assign lightweight models (`fast`) to high-frequency routing, classification, and formatting nodes; `balanced` models to structured tool use; and `reasoning` models exclusively to complex planning, code critique, or compliance synthesis.

4. **Q: What replaced `langgraph.prebuilt.create_react_agent` in `langchain/langgraph >= 1.0.0`?**  
   **A:** `from langchain.agents import create_agent` is the current unified v1 factory built on LangGraph's runtime, supporting scoped `tools`, `system_prompt`, structured `response_format`, and middleware hooks.

5. **Q: Why validate an `AgentSpec` registry at startup before serving traffic?**  
   **A:** Startup checks catch configuration bugs immediately (e.g., a `read_only=True` agent accidentally granted a write tool, overlapping capability declarations, or missing tool references) before any user request hits production.

---

## 19. Official Documentation & References

- [LangChain Multi-Agent Overview](https://docs.langchain.com/oss/python/langchain/multi-agent)
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Graph API (`context_schema`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
