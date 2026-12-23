# Notes — Travel Planning Agent

> Module: **15 — Real-World Projects** | Project: **09 — Travel Planning Agent**

## 1. Introduction

Travel planning is a classic real-world **constraint satisfaction + multi-tool + human approval** workflow. You must pull real-time availability from separate verticals (flights, lodging, activities), respect traveler preferences, enforce hard budgets and non-overlapping schedules, adapt gracefully when options are too expensive or sold out, and *never* book a non-refundable ticket before the traveler explicitly confirms the itemized price.

## 2. Problem Statement & Scope

**Problem:** Turn a structured trip request (`destination`, `nights`, `budget`, `interests`) plus saved traveler preferences into a balanced, budget-compliant day-by-day itinerary, then safely book all selected components only after user confirmation.

**In Scope:**
- Cross-session traveler preferences loaded from `InMemoryStore` via `Runtime[TravelContext]`.
- Parallel provider search (`flights`, `hotels`, `activities`) via `Send`.
- Deterministic cost & constraint checker (`total <= budget`, daily activity cap).
- Bounded re-plan loop swapping expensive tiers for lower-cost alternatives when over budget.
- Day-by-day itinerary drafting personalized with traveler preferences.
- `interrupt()` booking confirmation gate with itemized quote and user-editable abort option.
- Idempotent booking execution generating deterministic confirmation codes (`FLT-...`, `HTL-...`, `ACT-...`).

**Out of Scope (offline capstone):**
- Live GDS/Amadeus APIs, real payment tokenization, and dynamic multi-city routing.

## 3. Why LangGraph Fits

- **Concurrent Multi-Vertical Search (`Send`):** Fetching flights, hotels, and activities in parallel cuts trip-planning latency by ~3x compared to sequential tool calls.
- **Explicit Optimization Cycle:** Over-budget plans loop back through `solve_constraints` cleanly until valid or exhausted.
- **Safe Transaction Boundary (`interrupt()`):** Separates *planning* from *spending money*, surviving hours or days while the traveler decides.
- **Long-Term Personalization (`InMemoryStore`):** Remembers seat preference, loyalty tier, or dietary constraints across future trips.

## 4. Core Concepts & State Schema Design

- **`TravelContext` (immutable `dataclass`):** `traveler_id: str`, `currency: str = "USD"`.
- **`TravelState` (`TypedDict`):**
  - `destination`, `nights`, `budget`, `interests`.
  - `preferences`: dict loaded from `runtime.store`.
  - `options`: `Annotated[list[dict[str, Any]], operator.add]` merged from parallel `Send` provider searches.
  - `tier_index`: selects comfort vs. value bundle (`0` = preferred, `1` = balanced/budget).
  - `replan_count` / `max_replans`: loop bounds.
  - `selected_bundle`: chosen flight, hotel, activities, and exact `total_cost`.
  - `within_budget`: `bool`.
  - `itinerary`: formatted day-by-day plan.
  - `booking_approved`: `bool`.
  - `confirmations`: dict of idempotent reservation codes.
  - `audit_log`: `Annotated[list[str], operator.add]`.

## 5. How It Works Internally

1. **`load_preferences`:** Reads `("travelers", traveler_id, "preferences")` from `runtime.store`.
2. **`dispatch_providers` (`Send`):** Fans out three concurrent `search_provider` workers (`flights`, `hotels`, `activities`).
3. **`search_provider`:** Returns sorted candidate options (highest comfort first) for its vertical into `options`.
4. **`solve_constraints`:** Picks the flight + hotel at `tier_index`, picks up to `nights` matching activities, computes exact `total_cost = flight + hotel * nights + sum(activities)`.
   - If `total_cost <= budget` → `Command(goto="draft_itinerary", update={"within_budget": True})`.
   - Else if `replan_count < max_replans` → increment `tier_index` and `replan_count`, looping back to `solve_constraints`!
   - Else → `Command(goto="draft_itinerary", update={"within_budget": False})` (surfaces over-budget caveat transparently).
5. **`draft_itinerary`:** Builds a day-by-day schedule incorporating saved preferences (e.g., `window` seat note).
6. **`confirm_booking`:** Calls `interrupt({"destination": ..., "total_cost": ..., "budget": ..., "within_budget": ..., "bundle": ...})`. Resumes cleanly with `{"approved": True|False}`.
7. **`execute_booking`:** Generates deterministic SHA-256 confirmation IDs keyed on `(traveler_id, destination, flight_id, hotel_id)`—only ever reached after approval.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    START([START]) --> PREF["load_preferences<br/>(runtime.store)"]
    PREF -->|"Send() x3"| F["search_provider<br/>(flights)"]
    PREF -->|"Send() x3"| H["search_provider<br/>(hotels)"]
    PREF -->|"Send() x3"| A["search_provider<br/>(activities)"]
    F -->|"operator.add"| SOLVE["solve_constraints<br/>(Exact cost & budget check)"]
    H -->|"operator.add"| SOLVE
    A -->|"operator.add"| SOLVE
    SOLVE -->|"Over budget & replans left"| SOLVE
    SOLVE -->|"Fits budget or max replans"| ITIN["draft_itinerary<br/>(Day-by-day schedule)"]
    ITIN --> HITL["confirm_booking<br/>(interrupt() itemized quote)"]
    HITL -->|"approved=True"| BOOK["execute_booking<br/>(Idempotent confirmation IDs)"]
    HITL -->|"approved=False"| END([END])
    BOOK --> END
```

## 7. Important APIs, Classes, Methods, and Parameters

| API | Module | Role in This Project |
| :--- | :--- | :--- |
| `InMemoryStore` | `langgraph.store.memory` | Stores cross-session traveler preferences |
| `InMemorySaver` | `langgraph.checkpoint.memory` | Checkpoints state for `interrupt()` booking approval |
| `Send(node, payload)` | `langgraph.types` | Runs flight, hotel, and activity searches concurrently |
| `Command(goto=..., update=...)` | `langgraph.types` | Drives re-plan loop and post-approval routing |
| `interrupt(payload)` + `Command(resume=...)` | `langgraph.types` | Requires explicit confirmation before spending money |
| `Runtime[TravelContext]` | `langgraph.runtime` | Exposes immutable `traveler_id` and `store` |

## 8. Syntax & Code Explanations

**Deterministic Constraint Re-Planning:**
```python
if total <= state["budget"]:
    return Command(goto="draft_itinerary", update={..., "within_budget": True})
if state["replan_count"] < state["max_replans"]:
    return Command(goto="solve_constraints", update={"tier_index": tier + 1, "replan_count": state["replan_count"] + 1})
return Command(goto="draft_itinerary", update={..., "within_budget": False})
```
Notice the strict numeric check and bounded `replan_count`: an LLM is never trusted to add flight + hotel + tax + activities!

## 9. Step-by-Step Implementation

1. Define `TravelContext`, `TravelState`, and `ProviderTaskState`.
2. Populate mock `PROVIDER_DATA` with multiple price/comfort tiers for flights, hotels, and activities.
3. Implement `load_preferences` reading from `runtime.store`.
4. Implement `dispatch_providers` (`Send`) and `search_provider`.
5. Implement `solve_constraints` with deterministic pricing and bounded downgrade re-plan loop.
6. Implement `draft_itinerary`, `confirm_booking` (`interrupt()`), and `execute_booking` (idempotent SHA-256 IDs).
7. Compile with `InMemorySaver()` and `InMemoryStore()`, seed a traveler preference (`seat_pref="window"`), and assert automatic downgrade + HITL confirmation.

## 10. Practical Architecture Code (`langgraph>=1.0.0`)

See [code/01_travel_planning_agent.py](./code/01_travel_planning_agent.py). It verifies cross-session preference recall, automatic over-budget re-planning, zero premature bookings prior to approval, and idempotent booking IDs.

## 11. Expected Output

> **Note:** `langgraph` is not preinstalled in this audit environment; output below is **illustrative** of running `code/01_travel_planning_agent.py` with `langgraph>=1.0.0`.

```text
[Travel Plan] Replans=1 | Total=$1040.00 (budget=$1200.00, within_budget=True)
[HITL Quote] {'destination': 'Tokyo', 'total_cost': 1040.0, 'budget': 1200.0, 'within_budget': True, ...}
[Booked] confirmations={'flight': 'FLT-...', 'hotel': 'HTL-...', 'activities': ['ACT-...']}
All assertions passed.
```

## 12. Real-World Production Deployment Considerations

- **Saga Compensation Pattern:** What if `book_flight()` succeeds and `book_hotel()` fails (sold out)? Implement compensating actions (void/cancel flight hold within 24h) or two-phase soft holds before charging cards.
- **Price & Inventory Re-Verification:** Prices drift between planning and user approval hours later; re-check live price inside a node immediately before final charge, and re-`interrupt()` if price increased beyond tolerance (e.g., > 2%).
- **Timezone & Transit Buffers:** Compute real travel time between airport/hotel/activities using routing APIs so schedules never overlap.
- **PCI Compliance:** Never store raw card numbers in LangGraph state or checkpoints—pass tokenized payment references from Stripe/PSP.

## 13. Advantages & Limitations

**Advantages:**
- Exact budget math prevents embarrassing over-budget recommendations.
- Parallel `Send` search keeps multi-vertical planning fast.
- Explicit `interrupt()` boundary protects users from accidental bookings.

**Limitations:**
- Greedy tier-based downgrade works cleanly for small catalogs; large combinatorial trips benefit from ILP/CP-SAT optimization solvers.
- Mock provider catalog does not simulate mid-checkout inventory disappearance (addressed by saga compensation in prod).

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Letting an LLM sum multi-night hotel rates and flights | Budget silently exceeded | Compute all totals in plain Python |
| Booking immediately after `solve_constraints` | Unexpected charges before user consents | Gate booking behind `interrupt()` with itemized quote |
| Not re-checking live price after multi-hour `interrupt()` pause | User charged stale/higher price | Re-quote before charging; re-interrupt on drift |
| No compensation logic for partial booking failures | Stranded flight without hotel | Use saga rollback/holds when booking multiple providers |

## 15. Best Practices

- Always show itemized cost breakdown (flight, hotel × nights, activities, total vs. budget) inside the `interrupt()` payload.
- Store traveler preferences in `BaseStore` rather than asking the same questions every trip.
- Make every reservation call idempotent using a deterministic booking key.

## 16. Comparison with Alternative Designs

| Dimension | Sequential Chat Planner | Prompt-Only Budget Check | Constraint-Solving LangGraph |
| :--- | :--- | :--- | :--- |
| Search latency | Slow (3× sequential) | Slow | Fast (`Send` parallel fan-out) |
| Budget accuracy | Weak | Unreliable | Exact deterministic Python |
| Over-budget recovery | Manual back-and-forth | Manual | Automatic bounded re-plan loop |
| Booking safety | High risk | High risk | Native `interrupt()` + idempotency |

## 17. Key Takeaways

- Pair parallel `Send` search with deterministic constraint solvers for reliable multi-vertical planning.
- Always separate *itinerary confirmation* from *booking execution* with `interrupt()` and idempotency keys.
- In production multi-provider bookings, plan for price drift and saga compensations.

## 18. Interview Questions & Answers

**Q1. What happens in production if a user approves a quote 6 hours after `interrupt()`, and the flight price jumped by $200?**
Never blindly charge the new price. Add a `recheck_live_prices` step after `confirm_booking` returns approved: if the price drifted beyond a small tolerance (e.g., > $10), update state and trigger a fresh `interrupt()` presenting the revised total before calling payment APIs.

**Q2. How do you handle partial failure where the flight books successfully but the hotel returns "sold out"?**
Implement the **Saga Pattern**: prefer temporary holds before final capture, record every completed booking step in state, and on downstream failure invoke compensating actions (cancel the flight hold, or pause via `interrupt()` offering an alternate hotel before cancelling).

**Q3. Why use `InMemoryStore` / `PostgresStore` for traveler preferences instead of keeping them in `TravelState`?**
`TravelState` resets for each new trip (`thread_id`), whereas preferences (window seat, vegetarian meals, budget style) persist across *all* trips over years and belong in user-scoped `BaseStore` namespaces.

**Q4. How do you prevent infinite re-planning if *every* flight + hotel exceeds the user's budget?**
Bound `replan_count < max_replans` (and verify `tier_index` doesn't exceed available catalog tiers). Once exhausted, exit cleanly to `draft_itinerary` with `within_budget=False`, transparently explaining the cheapest available option and how far over budget it is.

**Q5. Why use deterministic SHA-256 idempotency keys for reservations?**
If a network timeout causes a retry right after the provider charged the card, sending the same idempotency key ensures the provider returns the *existing* confirmation rather than double-booking the traveler.

## 19. Official Documentation & References

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Use the Graph API (`Send`, `Command`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Interrupts (HITL)](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [Persistence & Long-Term Memory](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)
