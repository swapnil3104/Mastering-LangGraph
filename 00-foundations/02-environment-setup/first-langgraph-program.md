# 🚀 Your First LangGraph Program

> Build, visualize, run, stream, and persist your **first real LangGraph applications**—starting with a **zero-API-key deterministic graph** and graduating to a **multi-turn stateful LLM chatbot with memory**.

---

## 📑 Table of Contents

1. [🎯 Learning Goals & What You Will Build](#-1-learning-goals--what-you-will-build)
2. [🏗️ The 5-Step LangGraph Recipe](#-2-the-5-step-langgraph-recipe)
3. [💻 Program 1: Zero-API-Key Conditional Graph](#-3-program-1-zero-api-key-conditional-graph)
4. [📊 Visualizing Your Graph (ASCII & Mermaid)](#-4-visualizing-your-graph-ascii--mermaid)
5. [💻 Program 2: Stateful Multi-Turn Chatbot (With Memory!)](#-5-program-2-stateful-multi-turn-chatbot-with-memory)
6. [📡 Streaming Responses in Real Time](#-6-streaming-responses-in-real-time)
7. [🔍 Verifying LangSmith Tracing (Optional)](#-7-verifying-langsmith-tracing-optional)
8. [📐 Execution Trace & Token Growth Model](#-8-execution-trace--token-growth-model)
9. [🧪 Mini-Project Extension: Add a Tool-Calling Loop](#-9-mini-project-extension-add-a-tool-calling-loop)
10. [⚠️ Common First-Program Mistakes & Fixes](#-10-common-first-program-mistakes--fixes)
11. [🎤 Interview & Review Points](#-11-interview--review-points)
12. [⚡ Quick Revision](#-12-quick-revision)
13. [📖 Official Documentation & References](#-13-official-documentation--references)

---

## 🎯 1. Learning Goals & What You Will Build

By the end of this hands-on guide, you will have built and executed:

| Milestone | API Key Required? | Concepts Practiced |
| :--- | :---: | :--- |
| **Program 1: Greeting Router** | ❌ None | `StateGraph`, `TypedDict`, conditional edge, `compile()`, `invoke()` |
| **Visualization** | ❌ None | `draw_mermaid()`, `draw_ascii()` |
| **Program 2: Memory Chatbot** | ✅ Any provider *(or Ollama local)* | `add_messages`, `InMemorySaver`, `thread_id`, multi-turn state |
| **Streaming** | Optional | `.stream(stream_mode="updates")` & `"values"` |
| **Mini-Project: Tool Loop** | ✅ Any provider | Cyclic ReAct-style `model <-> tools` graph |

---

## 🏗️ 2. The 5-Step LangGraph Recipe

Every graph you ever build—from 20 lines to 20,000 lines—follows this exact rhythm:

```mermaid
flowchart LR
    S1["1. Define State<br/>(TypedDict + Reducers)"] --> S2["2. Write Nodes<br/>(Functions -> partial dict)"]
    S2 --> S3["3. Wire Edges<br/>(START, normal, conditional, END)"]
    S3 --> S4["4. Compile Graph<br/>(checkpointer=...)"]
    S4 --> S5["5. Invoke / Stream<br/>(input + config)"]
```

---

## 💻 3. Program 1: Zero-API-Key Conditional Graph

Save as `first_graph.py` and run `python first_graph.py`.

```python
"""Program 1: A deterministic conditional-routing LangGraph (no API key needed)."""
from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END

# ── Step 1: Define the shared State schema ──────────────────────────────
class GreetingState(TypedDict):
    user_name: str
    hour_24: int
    time_period: str
    greeting: str

# ── Step 2: Define Node functions ───────────────────────────────────────
def classify_time(state: GreetingState) -> dict:
    hour = state["hour_24"]
    if 5 <= hour < 12:
        period = "morning"
    elif 12 <= hour < 18:
        period = "afternoon"
    else:
        period = "evening"
    return {"time_period": period}

def morning_node(state: GreetingState) -> dict:
    return {"greeting": f"Good morning, {state['user_name']}! Ready to build graphs?"}

def afternoon_node(state: GreetingState) -> dict:
    return {"greeting": f"Good afternoon, {state['user_name']}! Keep shipping!"}

def evening_node(state: GreetingState) -> dict:
    return {"greeting": f"Good evening, {state['user_name']}! Great time to review notes."}

# ── Step 2b: Define Conditional Router ──────────────────────────────────
def route_by_period(state: GreetingState) -> Literal["morning", "afternoon", "evening"]:
    return state["time_period"]  # type: ignore[return-value]

# ── Step 3: Assemble the Graph ──────────────────────────────────────────
builder = StateGraph(GreetingState)

builder.add_node("classify_time", classify_time)
builder.add_node("morning", morning_node)
builder.add_node("afternoon", afternoon_node)
builder.add_node("evening", evening_node)

builder.add_edge(START, "classify_time")
builder.add_conditional_edges(
    "classify_time",
    route_by_period,
    {
        "morning": "morning",
        "afternoon": "afternoon",
        "evening": "evening",
    },
)
builder.add_edge("morning", END)
builder.add_edge("afternoon", END)
builder.add_edge("evening", END)

# ── Step 4: Compile ─────────────────────────────────────────────────────
graph = builder.compile()

# ── Step 5: Execute ─────────────────────────────────────────────────────
if __name__ == "__main__":
    for name, hour in [("Aarav", 9), ("Maya", 15), ("Sam", 21)]:
        result = graph.invoke(
            {"user_name": name, "hour_24": hour, "time_period": "", "greeting": ""}
        )
        print(f"[hour={hour:02d}] {result['greeting']}")
```

**Expected Output:**
```text
[hour=09] Good morning, Aarav! Ready to build graphs?
[hour=15] Good afternoon, Maya! Keep shipping!
[hour=21] Good evening, Sam! Great time to review notes.
```

---

## 📊 4. Visualizing Your Graph (ASCII & Mermaid)

Add these two lines to `first_graph.py` to inspect the compiled topology:

```python
# Export Mermaid code (paste into Markdown, Notion, GitHub, or mermaid.live)
print(graph.get_graph().draw_mermaid())

# Print ASCII art in terminal (requires `grandalf`)
# print(graph.get_graph().draw_ascii())
```

The resulting graph structure looks like:

```mermaid
flowchart TD
    START((START)) --> CT["classify_time"]
    CT --> M["morning"]
    CT --> A["afternoon"]
    CT --> E["evening"]
    M --> END((END))
    A --> END
    E --> END
```

---

## 💻 5. Program 2: Stateful Multi-Turn Chatbot (With Memory!)

Save as `first_chatbot.py`. Ensure `.env` contains your provider API key (or swap `init_chat_model` to `"ollama:llama3.2"` for free local execution).

```python
"""Program 2: Multi-turn stateful chatbot using MessagesState + InMemorySaver."""
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.checkpoint.memory import InMemorySaver

load_dotenv()

# Provider-agnostic initialization (swap easily!)
model = init_chat_model("openai:gpt-4o-mini")
# model = init_chat_model("anthropic:claude-sonnet-4-5")
# model = init_chat_model("google_genai:gemini-2.5-flash")
# model = init_chat_model("ollama:llama3.2")

def call_model(state: MessagesState) -> dict:
    response = model.invoke(state["messages"])
    # MessagesState uses the `add_messages` reducer automatically!
    return {"messages": [response]}

builder = StateGraph(MessagesState)
builder.add_node("model", call_model)
builder.add_edge(START, "model")
builder.add_edge("model", END)

# Attach checkpointer for short-term thread memory
checkpointer = InMemorySaver()
chatbot = builder.compile(checkpointer=checkpointer)

# Thread 1: Alice introduces herself
alice_cfg = {"configurable": {"thread_id": "alice-session"}}
r1 = chatbot.invoke({"messages": [HumanMessage(content="Hi, I'm Alice and I love graphs.")]}, alice_cfg)
print("Turn 1:", r1["messages"][-1].content)

r2 = chatbot.invoke({"messages": [HumanMessage(content="What is my name and interest?")]}, alice_cfg)
print("Turn 2:", r2["messages"][-1].content)

# Thread 2: Isolated session (does NOT know Alice!)
bob_cfg = {"configurable": {"thread_id": "bob-session"}}
r3 = chatbot.invoke({"messages": [HumanMessage(content="What is my name?")]}, bob_cfg)
print("Bob Turn 1:", r3["messages"][-1].content)
```

> **Magic moment:** Turn 2 remembers Alice's name and interest solely because of `checkpointer` + matching `thread_id`. Bob's separate `thread_id` is completely isolated!

---

## 📡 6. Streaming Responses in Real Time

Replace `.invoke()` with `.stream()` to watch nodes execute step by step:

```python
# Stream only the delta returned by each node
for chunk in graph.stream(
    {"user_name": "Priya", "hour_24": 10, "time_period": "", "greeting": ""},
    stream_mode="updates",
):
    print("Update:", chunk)

# Output:
# Update: {'classify_time': {'time_period': 'morning'}}
# Update: {'morning': {'greeting': 'Good morning, Priya! Ready to build graphs?'}}
```

---

## 🔍 7. Verifying LangSmith Tracing (Optional)

Set these variables in `.env` and re-run `first_chatbot.py`:

```ini
LANGSMITH_TRACING=true
LANGSMITH_API_KEY="lsv2_your_key"
LANGSMITH_PROJECT="langgraph-foundations"
```

Open https://smith.langchain.com → select project **`langgraph-foundations`** → inspect the exact input messages, latency, token counts, and node graph trace!

---

## 📐 8. Execution Trace & Token Growth Model

In a naive unbounded multi-turn chatbot storing *every* message in `MessagesState`, total prompt tokens sent on turn $k$ grow linearly—so **cumulative tokens across $N$ turns grow quadratically**:

# Cumulative Token Cost Over $N$ Turns (Without Trimming)

$$
T_{\text{total}}(N) = \sum_{k=1}^{N} (k \cdot \bar{t}) = \bar{t} \cdot \frac{N(N + 1)}{2} = \mathcal{O}(N^{2})
$$

Where $\bar{t}$ is average tokens per turn.  
*Production takeaway:* In later modules, you'll prevent runaway costs by **trimming messages**, **summarizing older turns**, or storing long-term facts in a **Store**.

---

## 🧪 9. Mini-Project Extension: Add a Tool-Calling Loop

Upgrade Program 2 into a **cyclic tool-calling agent** with just one extra node and conditional edge:

```python
from langchain_core.tools import tool
from langgraph.prebuilt import ToolNode, tools_condition

@tool
def multiply(a: int, b: int) -> int:
    """Multiply two integers."""
    return a * b

tools = [multiply]
model_with_tools = model.bind_tools(tools)

def agent_node(state: MessagesState) -> dict:
    return {"messages": [model_with_tools.invoke(state["messages"])]}

builder = StateGraph(MessagesState)
builder.add_node("agent", agent_node)
builder.add_node("tools", ToolNode(tools))

builder.add_edge(START, "agent")
# Routes to "tools" if model emitted tool_calls, else END
builder.add_conditional_edges("agent", tools_condition)
builder.add_edge("tools", "agent")  # <-- Cycle back to model!

calc_agent = builder.compile(checkpointer=InMemorySaver())
```

```mermaid
flowchart LR
    START((START)) --> AG["agent"]
    AG -->|"tool_calls present"| TL["tools"]
    TL --> AG
    AG -->|"final answer"| END((END))
```

---

## ⚠️ 10. Common First-Program Mistakes & Fixes

| ❌ Mistake | ✅ Fix |
| :--- | :--- |
| Forgetting to call `.compile()` before `.invoke()` | Always compile: `app = builder.compile()` |
| Missing `thread_id` in `config` with checkpointer | Pass `config={"configurable": {"thread_id": "unique-id"}}` |
| Missing `load_dotenv()` at top of script | Call `load_dotenv()` *before* `init_chat_model(...)` |
| Conditional router returns an unmapped string | Match exact node names or pass a `path_map` dict |
| Returning `{"messages": response}` instead of `[response]` | Wrap single message in a list: `{"messages": [response]}` |

---

## 🎤 11. Interview & Review Points

- **Q1: What does `MessagesState` give you over a plain `TypedDict`?**  
  *It predefines `messages: Annotated[list[AnyMessage], add_messages]`, ensuring new messages append and edits/deletes merge cleanly by message `id`.*
- **Q2: Why does an untrimmed chat history scale as $\mathcal{O}(N^2)$ tokens?**  
  *Every new turn re-sends all prior turns; summing $1 + 2 + \dots + N$ yields $N(N+1)/2$.*
- **Q3: How do you isolate two simultaneous users in the same compiled graph?**  
  *Assign distinct `thread_id` values in `config["configurable"]`.*

---

## ⚡ 12. Quick Revision

- **5-step build loop:** `State` → `Nodes` → `Edges` → `compile()` → `invoke()` / `stream()`.
- **Visualize:** `graph.get_graph().draw_mermaid()`
- **Memory formula:** `InMemorySaver()` + `config={"configurable": {"thread_id": "..."}}`.
- **Token growth:** $T_{\text{total}}(N) = \bar{t} \cdot \frac{N(N+1)}{2}$.

---

## 📖 13. Official Documentation & References

| Resource | URL |
| :--- | :--- |
| **LangGraph Quickstart** | https://docs.langchain.com/oss/python/langgraph/quickstart |
| **LangGraph Streaming** | https://docs.langchain.com/oss/python/langgraph/streaming |
| **LangSmith Tracing Quickstart** | https://docs.langchain.com/langsmith/observability-quickstart |
| **Previous Note** | [project-structure.md](./project-structure.md) |
| **Next Module** | [langchain-overview.md](../03-understanding-the-ecosystem/langchain-overview.md) |
