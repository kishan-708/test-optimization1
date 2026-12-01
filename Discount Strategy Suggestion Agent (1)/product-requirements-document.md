# Product Requirements Document (PRD)

**Title:** Discount Strategy Suggestion Agent
**Date:** 2026-10-22
**Owner:** Sales Operations
**Solution Category:** AI Agent

## Product Purpose & Value Proposition

**Elevator Pitch:**
Sales reps today apply discounts based on gut feel, risking margin erosion or lost deals. This AI agent gives them real-time, margin-aware discount recommendations drawn directly from SAP S/4HANA Cloud — helping them close deals confidently while protecting profitability.

**Business Need:**
Sales representatives lack access to contextual intelligence when negotiating discounts. They cannot quickly assess how a proposed discount affects the deal margin relative to the product cost and pricing conditions stored in S/4HANA. This leads to either over-discounting (margin erosion) or under-discounting (lost deals).

**Expected Value:**
Increase average deal margin from ~20% to ~22–23% within 1 year of go-live by surfacing margin-safe discount boundaries to sales reps at the point of negotiation.

**Product Objectives (Prioritized):**
1. Provide real-time, margin-aware discount recommendations grounded in live S/4HANA data.
2. Reduce the time a sales rep spends calculating acceptable discount ranges during negotiations.
3. Improve consistency of discount decisions across the sales team by applying unified margin guardrails.

## Business Metrics

| Metric | Baseline | Target | Timeline | Process / Capability | Source |
|--------|----------|--------|----------|----------------------|--------|
| Average deal margin | ~20% | ~22–23% (+2–3 pp) | 1 year post go-live | Sales Price Calculation / Discount Strategy | user |

## Requirements

### Must-Have Requirements

**R1: Customer Order History Retrieval**
- **Problem to Solve:** Sales reps have no quick view of a customer's past order volume and pricing patterns before proposing a discount.
- **User Story:** As a sales representative, I need the agent to retrieve a customer's recent sales order history from S/4HANA so that I understand their purchasing patterns before proposing a discount.
- **Acceptance Criteria:**
  - Given a customer ID, when I ask the agent about the customer's orders, then the agent returns the last N sales orders with key fields (order value, items, net price).
- **Maps to Objective:** 1
- **Priority Rank:** 1

**R2: Pricing Conditions Retrieval**
- **Problem to Solve:** Active pricing conditions (list price, existing discount conditions) are not visible to the rep during negotiation.
- **User Story:** As a sales representative, I need the agent to fetch the current pricing conditions for a customer/product combination so that I know the starting pricing basis before negotiating.
- **Acceptance Criteria:**
  - Given a customer and material, when I query the agent, then it returns the active condition records including list price and any existing customer-specific discounts.
- **Maps to Objective:** 1
- **Priority Rank:** 2

**R3: Discount Impact Simulation**
- **Problem to Solve:** Reps cannot instantly see the margin impact of a proposed discount without running a manual calculation or asking finance.
- **User Story:** As a sales representative, I need the agent to simulate the financial impact of a proposed discount on an order so that I can assess whether it stays within acceptable margin boundaries.
- **Acceptance Criteria:**
  - Given a proposed discount percentage, when I ask the agent, then it uses the S/4HANA sales order simulation API and returns the resulting net value and estimated margin impact.
- **Maps to Objective:** 1, 2
- **Priority Rank:** 3

**R4: Margin-Aware Discount Recommendation**
- **Problem to Solve:** Reps need an actionable suggestion, not just raw data.
- **User Story:** As a sales representative, I need the agent to recommend a specific discount range with a rationale so that I can respond to the customer quickly and confidently.
- **Acceptance Criteria:**
  - Given order and pricing data, when I ask for a recommendation, then the agent returns a suggested discount percentage, the resulting margin, and a plain-language rationale (e.g., "Suggested 8% — keeps margin at 21.5%, within the 20% floor").
- **Maps to Objective:** 1, 2
- **Priority Rank:** 4

**R5: Natural Language Interaction**
- **Problem to Solve:** Reps need to interact with the agent during live negotiations without switching tools or learning a query syntax.
- **User Story:** As a sales representative, I need to ask the agent questions in plain language so that I can get recommendations without interrupting my workflow.
- **Acceptance Criteria:**
  - Given a natural language question about discount options, when I submit it, then the agent responds with a clear recommendation in under 10 seconds.
- **Maps to Objective:** 2, 3
- **Priority Rank:** 5

## Solution Architecture

**Architecture Overview:**
A Python AI agent (A2A protocol) deployed on SAP BTP. The agent connects to SAP S/4HANA Cloud Public Edition via authenticated OData API calls, gathering order history, pricing conditions, and simulation results. An LLM (via SAP Generative AI Hub) synthesizes the data into contextual recommendations.

**Key Components:**
- Python AI Agent (A2A): core reasoning and orchestration layer
- SAP S/4HANA Cloud Public Edition OData APIs: data source for orders, pricing, and simulation
- SAP Generative AI Hub (LLM): natural language understanding and recommendation generation
- Agent tools: one tool per API operation (fetch orders, fetch pricing conditions, fetch sales price, simulate order, fetch billing history)

**Integration Points:**
- `CE_SALESORDER_0001`: read customer sales orders (read-only)
- `API_SLSPRICINGCONDITIONRECORD_SRV`: read active pricing condition records (read-only)
- `SALESPRICE_0001`: retrieve current sales prices (read-only)
- `CE_SALESORDERSIMULATION_0001`: simulate order with proposed discount (read-only, no commit)
- `CE_BILLINGDOCUMENT_0001`: read historical billing documents for context (read-only)

### Agent Extensibility & Instrumentation

**Agent Extensibility:**
- The agent is designed with one Python tool per API operation, making it straightforward to add new tools (e.g., customer credit status, rebate eligibility) as extension points.
- A skill-loading mechanism allows future business-specific prompt extensions to be injected without modifying core agent logic.

**Business Step Instrumentation:**
- All five key business milestones are instrumented with structured log statements following the pattern `[MILESTONE_ID].[achieved|missed]: [description]`.
- Logs enable monitoring of agent execution paths in production and support debugging of incomplete recommendation flows.

### Automation & Agent Behaviour

**Automation Level:** ML-assisted / Autonomous agent (read-only actions; no write-back to S/4HANA)

**Actions the system performs without human approval:**
- Retrieves customer orders, pricing conditions, sales prices, and billing history from S/4HANA
- Runs order price simulation (no commit)
- Generates discount recommendation with rationale

**Actions that require human review or approval:**
- Applying any discount to an actual sales order (always performed by the sales rep in S/4HANA, never by the agent)

**Model or engine used:** LLM via SAP Generative AI Hub

**Knowledge & data sources accessed:**
- SAP S/4HANA Cloud Public Edition: customer sales orders, pricing conditions, sales prices, billing documents (live, read-only)

**Tools or connectors invoked:**
- `fetch_sales_orders`: reads customer sales order history — read-only
- `fetch_pricing_conditions`: reads active pricing condition records — read-only
- `fetch_sales_price`: retrieves current list/customer prices — read-only
- `simulate_order_pricing`: simulates order with proposed discount to assess margin impact — read-only, no commit
- `fetch_billing_history`: reads historical billing documents for pattern context — read-only

**Guardrails & fail-safes:**
- Agent never writes to or modifies any S/4HANA record; all API calls are read-only or simulation-only.
- If margin data is unavailable, the agent signals uncertainty and advises the rep to verify with finance before committing.
- If the proposed discount would breach the minimum margin floor (configurable), the agent explicitly flags this in its recommendation.
- Confidence threshold: if the agent cannot retrieve sufficient pricing data, it responds with a partial answer and a clear caveat rather than generating an unfounded recommendation.

## Milestones

### M1: Order & Pricing Data Retrieval

- **Description:** The agent successfully retrieves customer sales orders and active pricing conditions from S/4HANA Cloud.
- **Achieved when:** At least one sales order and one pricing condition record are returned for the queried customer/material combination.
- **Log on achievement:** `M1.achieved: customer order and pricing data retrieved for customer {customer_id}`
- **Log on miss:** `M1.missed: failed to retrieve order or pricing data for customer {customer_id} — check API connectivity and authorizations`

### M2: Margin Analysis

- **Description:** The agent computes the expected margin impact of a proposed discount using the simulation API.
- **Achieved when:** The sales order simulation returns a net value and the agent calculates the resulting margin percentage.
- **Log on achievement:** `M2.achieved: margin analysis completed — proposed discount {discount_pct}% yields margin {margin_pct}%`
- **Log on miss:** `M2.missed: margin analysis could not be completed — simulation API returned no result for order {order_id}`

### M3: Discount Recommendation Generated

- **Description:** The agent produces a contextualized discount recommendation with reasoning.
- **Achieved when:** The agent outputs a suggested discount percentage, resulting margin, and plain-language rationale.
- **Log on achievement:** `M3.achieved: discount recommendation generated — suggested {discount_pct}% for customer {customer_id}`
- **Log on miss:** `M3.missed: discount recommendation could not be generated — insufficient pricing data`

### M4: Sales Rep Interaction

- **Description:** The sales rep receives the recommendation via natural language within the negotiation timeframe.
- **Achieved when:** The agent returns a complete recommendation response to the sales rep's natural language query in under 10 seconds.
- **Log on achievement:** `M4.achieved: recommendation delivered to sales rep in {response_time_ms}ms`
- **Log on miss:** `M4.missed: response exceeded latency threshold or was incomplete`

### M5: Recommendation Tracked

- **Description:** The recommendation and its outcome context are logged for future analysis.
- **Achieved when:** The agent emits a structured log entry containing the customer ID, proposed discount, recommended discount, and margin outcome.
- **Log on achievement:** `M5.achieved: recommendation logged for customer {customer_id}, proposed {proposed_pct}%, recommended {recommended_pct}%, margin {margin_pct}%`
- **Log on miss:** `M5.missed: recommendation logging failed for customer {customer_id}`
