# ⚔️ LangGraph vs LangChain

> A crystal-clear, practical comparison of **LangChain** and **LangGraph**—their philosophies, abstractions, execution models, when to use one vs the other, and how they work **together** in modern production systems.

---

## 📑 Table of Contents

1. [🎯 The Short Answer (TL;DR)](#-1-the-short-answer-tldr)
2. [🧩 Visual Relationship Diagram](#-2-visual-relationship-diagram)
3. [📊 Comprehensive Side-by-Side Comparison](#-3-comprehensive-side-by-side-comparison)
4. [🏗️ Architectural Differences: LCEL DAG vs StateGraph](#-4-architectural-differences-lcel-dag-vs-stategraph)
5. [💻 Side-by-Side Code Comparison](#-5-side-by-side-code-comparison)
6. [🤝 Using LangChain and LangGraph Together](#-6-using-langchain-and-langgraph-together)
7. [🧭 Decision Framework & Formula](#-7-decision-framework--formula)
8. [🌍 Real-World Migration Case Study](#-8-real-world-migration-case-study)
9. [✅ Advantages & Trade-Offs](#-9-advantages--trade-offs)
10. [🔄 Migrating from Legacy Chains to LangGraph](#-10-migrating-from-legacy-chains-to-langgraph)
11. [⚠️ Common Myths & Mistakes](#-11-common-myths--mistakes)
12. [🎤 Interview Points](#-12-interview-points)
13. [⚡ Quick Revision](#-13-quick-revision)
14. [📖 Official Documentation & References](#-14-official-documentation--references)

---

## 🎯 1. The Short Answer (TL;DR)

They are **complementary, NOT competitors**—built by the same organization:

- **LangChain** = The **toolbox of standardized components & integrations** (chat models, embeddings, document loaders, vector stores, prompts, tool schemas, structured output wrappers) plus high-level quickstart agent abstractions.
- **LangGraph** = The **low-level stateful orchestration runtime** that wires components (from LangChain *or* anywhere else) into durable, cyclic, resumable, human-in-the-loop graphs.

> 💡 **Analogy:** **LangChain** gives you high-quality LEGO bricks (engines, sensors, wheels). **LangGraph** is the **programmable chassis, wiring harness, and flight controller** that runs them reliably in loops.

---

## 🧩 2. Visual Relationship Diagram

```mermaid
flowchart TB
    subgraph APP["Your AI Application"]
        direction TB
        subgraph LG["LangGraph (Orchestration & Runtime)"]
            S["State Schema + Reducers"]
            N["Nodes & Conditional Edges"]
            CP["Checkpointers & HITL Interrupts"]
            ST["Streaming & Time Travel"]
        end

        subgraph LC["LangChain (Integrations & Components)"]
            M["Chat Models (OpenAI, Anthropic, Gemini)"]
            T["Tools & @tool Decorators"]
            R["Retrievers / Vector Stores"]
            P["Prompts & Output Parsers"]
        end

        subgraph RAW["Non-LangChain Code"]
            PY["Pure Python / SQL / REST APIs / SDKs"]
        end
    end

    N --> M & T & R & P
    N --> PY
```

---

## 📊 3. Comprehensive Side-by-Side Comparison

| Dimension | LangChain | LangGraph |
| :--- | :--- | :--- |
| **Primary Purpose** | Provider-agnostic LLM integrations & rapid composition | Stateful, cyclic workflow orchestration & durable runtime |
| **Core Abstraction** | `Runnable`, chains (LCEL), agents, integrations | `StateGraph`, `Node`, `Edge`, `Reducer`, `@entrypoint`/`@task` |
| **Topology** | Primarily linear / branching **DAGs** | **Directed Cyclic Graphs** (loops, fan-out/fan-in, subgraphs) |
| **State Management** | Implicit (passed down chain or message history helper) | **Explicit, typed shared state** with reducers |
| **Persistence / Memory** | External history wrappers / message buffers | **Built-in Checkpointers** (`InMemorySaver`, SQLite, Postgres) + `Store` |
| **Human-in-the-Loop** | Limited / requires custom wrapper | **First-class** (`interrupt()`, `Command(resume=...)`) |
| **Streaming** | Token/chunk streaming along pipeline | Multi-mode (`values`, `updates`, `messages`, `custom`, `debug`) |
| **Time Travel / Replay** | ❌ Not built-in | ✅ Native checkpoint replay & forking |
| **Error Recovery** | Basic retries/fallbacks per Runnable | Step-level checkpoint recovery & graph fallback routing |
| **Dependency Requirement** | Standalone | Standalone (does **not** require `langchain`) |
| **Learning Curve** | Low (fast start) | Medium (requires graph & state thinking) |
| **Best Fit** | Standard RAG, extraction, structured output, quick agents | Custom agents, multi-agent systems, HITL, long-running flows |

---

## 🏗️ 4. Architectural Differences: LCEL DAG vs StateGraph

```mermaid
flowchart LR
    subgraph LCEL["LangChain LCEL (Acyclic Pipeline)"]
        direction LR
        P1["Prompt"] --> M1["ChatModel"] --> O1["OutputParser"]
    end

    subgraph GRAPH["LangGraph StateGraph (Cyclic Stateful Graph)"]
        direction LR
        START((START)) --> G1["Model Node"]
        G1 --> D{"Tool Call?"}
        D -- "Yes" --> T1["Tool Node"]
        T1 --> G1
        D -- "No" --> END((END))
    end
```

In LCEL, data flows **forward like water through a pipe**: `x | prompt | model | parser`.  
In LangGraph, nodes **read and patch a shared state** across iterative super-steps until a termination condition is reached.

---

## 💻 5. Side-by-Side Code Comparison

### 5.1 Pure LangChain (Best for Simple Linear Pipeline)

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain.chat_models import init_chat_model

# Linear pipeline: prompt -> model -> string parser
prompt = ChatPromptTemplate.from_template("Give one crisp tip about {topic}.")
model = init_chat_model("openai:gpt-4o-mini")  # or anthropic:claude-sonnet-4-5
chain = prompt | model | StrOutputParser()

print(chain.invoke({"topic": "Python typing"}))
```

### 5.2 Pure LangGraph (Best for Control Flow & State)

```python
from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END

class ReviewState(TypedDict):
    text: str
    iterations: int
    valid: bool

def check_length(state: ReviewState) -> dict:
    ok = len(state["text"]) >= 25
    return {"valid": ok, "iterations": state["iterations"] + 1}

def expand_text(state: ReviewState) -> dict:
    return {"text": state["text"] + " (expanded with concrete details)"}

def route(state: ReviewState) -> Literal["expand", "done"]:
    if state["valid"] or state["iterations"] >= 3:
        return "done"
    return "expand"

builder = StateGraph(ReviewState)
builder.add_node("check", check_length)
builder.add_node("expand", expand_text)
builder.add_edge(START, "check")
builder.add_conditional_edges("check", route, {"expand": "expand", "done": END})
builder.add_edge("expand", "check")

graph = builder.compile()
print(graph.invoke({"text": "Hello world", "iterations": 0, "valid": False}))
```

---

## 🤝 6. Using LangChain and LangGraph Together

In most real-world Python projects, you **combine both**: use LangChain's `init_chat_model`, `@tool`, and message types **inside** LangGraph nodes!

```python
from typing import Annotated
from typing_extensions import TypedDict
from langchain.chat_models import init_chat_model
from langchain_core.messages import AnyMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages

class ChatState(TypedDict):
    # LangGraph reducer + LangChain message abstraction
    messages: Annotated[list[AnyMessage], add_messages]

model = init_chat_model("openai:gpt-4o-mini")

def chatbot_node(state: ChatState) -> dict:
    response = model.invoke(state["messages"])
    return {"messages": [response]}

builder = StateGraph(ChatState)
builder.add_node("chatbot", chatbot_node)
builder.add_edge(START, "chatbot")
builder.add_edge("chatbot", END)

app = builder.compile()
```

> **Note:** In modern LangChain v1+, LangChain's high-level `create_agent` utility actually **runs on top of LangGraph** under the hood—giving you persistence, streaming, and HITL automatically!

---

## 🧭 7. Decision Framework & Formula

Use this simple scoring heuristic to choose your starting layer:

# Complexity Selection Score

$$
C_{\text{orch}} = 2 \cdot I_{\text{cycles}} + 2 \cdot I_{\text{HITL}} + 2 \cdot I_{\text{persist}} + 1 \cdot I_{\text{multi\_agent}} + 1 \cdot I_{\text{custom\_state}}
$$

Where each indicator $I_{(\cdot)} \in \{0, 1\}$.

| Score Range | Recommended Architecture |
| :---: | :--- |
| $C_{\text{orch}} = 0$ | **Plain LLM SDK** or **LangChain LCEL chain** |
| $1 \le C_{\text{orch}} \le 2$ | **LangChain high-level agent** (powered by LangGraph) or tiny `StateGraph` |
| $C_{\text{orch}} \ge 3$ | **Explicit LangGraph `StateGraph`** (+ LangChain integrations where helpful) |

---

## 🌍 8. Real-World Migration Case Study

**Scenario:** An enterprise RAG Q&A bot started as a linear LangChain pipeline:
`question -> retriever -> prompt -> llm -> answer`.

**What broke in production:**
1. Ambiguous user queries returned irrelevant chunks with no rewrite loop.
2. Users needed multi-turn memory persisting across server restarts.
3. Compliance wanted low-confidence answers routed to a fallback message.

**Solution:** Keep LangChain's `retriever` and `ChatModel` **unchanged**, wrap them inside 4 small LangGraph nodes (`rewrite`, `retrieve`, `grade`, `generate`), and attach a Postgres checkpointer.

---

## ✅ 9. Advantages & Trade-Offs

| Approach | ✅ Strength | ⚠️ Trade-Off |
| :--- | :--- | :--- |
| **LangChain Only** | Fastest path for standard chains & integrations | Struggles with custom cycles, HITL, durable resume |
| **LangGraph Only** | Minimal dependencies, maximum control | You write provider SDK wrappers & message formatting yourself |
| **LangChain + LangGraph** | Best of both worlds: rich ecosystem + durable engine | Slightly larger dependency footprint |

---

## 🔄 10. Migrating from Legacy Chains to LangGraph

| Legacy LangChain Pattern | Modern LangGraph Equivalent |
| :--- | :--- |
| `ConversationBufferMemory` | `MessagesState` + Checkpointer (`thread_id`) |
| `AgentExecutor` (legacy) | `StateGraph` tool-calling loop (or LangChain `create_agent` on LangGraph) |
| Custom `SequentialChain` | Explicit `add_edge(START, "a") -> "b" -> END` |
| `RouterChain` | `add_conditional_edges()` or `Command(goto=...)` |
| Manual `while` retry wrapper | Cyclic edge back to node with counter + `recursion_limit` |

---

## ⚠️ 11. Common Myths & Mistakes

| ❌ Myth / Mistake | ✅ Truth / Fix |
| :--- | :--- |
| *"LangGraph deprecated LangChain."* | False. LangChain remains the standard integrations & high-level agent layer. |
| *"You must migrate every LCEL chain to LangGraph."* | False. Keep simple linear sub-steps as LCEL chains and invoke them *inside* a node. |
| *"Using LangGraph means avoiding `langchain-core`."* | Often you'll still want `langchain-core` messages/tools even without full `langchain`. |

---

## 🎤 12. Interview Points

- **Q1: Explain LangChain vs LangGraph to a non-technical stakeholder.**  
  *LangChain provides the specialized tools and connectors to talk to AI models and databases; LangGraph is the workflow controller that coordinates them reliably, remembers progress, and handles loops and approvals.*
- **Q2: Can you use LangChain inside a LangGraph node?**  
  *Yes—that is the most common production pattern. A node can run an LCEL chain, a LangChain retriever, a raw SQL query, or a direct SDK call.*
- **Q3: When would you pick LCEL over `StateGraph`?**  
  *For stateless, strictly acyclic pipelines like `prompt | model | parser` where cycles, checkpoints, and HITL aren't needed.*

---

## ⚡ 13. Quick Revision

- **LangChain** = Components + Integrations + High-level abstractions (`Runnable`, models, tools, retrievers).
- **LangGraph** = Low-level Stateful Orchestration Runtime (`StateGraph`, cycles, checkpoints, HITL).
- **Selection Formula:** $C_{\text{orch}} = 2I_{\text{cycles}} + 2I_{\text{HITL}} + 2I_{\text{persist}} + I_{\text{multi\_agent}} + I_{\text{custom\_state}}$
- **Modern Rule:** Use **LangChain *inside* LangGraph** when you want speed *and* reliability.

---

## 📖 14. Official Documentation & References

| Resource | URL |
| :--- | :--- |
| **LangChain & LangGraph Unified Docs** | https://docs.langchain.com |
| **LangGraph vs LangChain Guidance** | https://docs.langchain.com/oss/python/langgraph/overview |
| **LangChain Python Overview** | https://docs.langchain.com/oss/python/langchain/overview |
| **Previous Note** | [why-langgraph.md](./why-langgraph.md) |
| **Next Recommended Note** | [core-concepts.md](./core-concepts.md) |
