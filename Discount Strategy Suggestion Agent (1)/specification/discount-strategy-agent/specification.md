# Specification: discount-strategy-agent

> **Guidelines**: Read all applicable guidelines before executing ANY tasks below:
> - [guidelines.md](../guidelines.md) — Universal execution rules
> - [guidelines-agent.md](../guidelines-agent.md) — Universal agent patterns
> - [guidelines-agent-python.md](../guidelines-agent-python.md) — Python implementation details
> - [guidelines-agent-skills.md](../guidelines-agent-skills.md) — Runtime skills patterns
> - [guidelines-agent-mcp.md](../guidelines-agent-mcp.md) — MCP integration patterns

---

## Basic Setup

- [x] Read the project input (`product-requirements-document.md`, `intent.md`)
- [x] Bootstrap agent code in `assets/discount-strategy-agent/` using instructions from the sap-agent-bootstrap section (invoke from inside `assets/discount-strategy-agent/`, use copy commands — do NOT create files manually)
- [x] Install dependencies, validate the agent starts and responds at `/.well-known/agent.json`

---

## Runtime Skills

- [x] Evaluate whether a runtime skill is needed for the discount recommendation reasoning (multi-step workflow: fetch → simulate → recommend). If yes, create `assets/discount-strategy-agent/app/skills/discount-recommendation/SKILL.md` with step-by-step discount reasoning instructions, margin guardrail rules, and a recommended response template.

---

## Project-Specific Tasks

### R1 — Customer Order History Retrieval

- [x] Implement tool `fetch_sales_orders(customer_id: str, max_results: int = 10) -> list[dict]` that queries sales orders for a given customer from S/4HANA via MCP.
  - Uses the `CE_SALESORDER_0001` MCP server tool.
  - Returns order number, order date, total net value, currency, and items summary.
  - Never calls the OData API directly — always via MCP tool.
- [x] Expose this tool to the agent via `get_mcp_tools()` loading pattern.
- [x] Agent system prompt must instruct: "Always retrieve the customer's recent sales order history before proposing a discount recommendation."

### R2 — Pricing Conditions Retrieval

- [x] Implement tool `fetch_pricing_conditions(customer_id: str, material_id: str) -> list[dict]` that retrieves active pricing condition records for a customer/material combination.
  - Uses the `API_SLSPRICINGCONDITIONRECORD_SRV` MCP server tool.
  - Returns condition type, condition rate, unit, validity dates.
- [x] Include list price and any customer-specific discount conditions in the returned data.

### R3 — Sales Price Retrieval

- [x] Implement tool `fetch_sales_price(customer_id: str, material_id: str, sales_org: str) -> dict` that retrieves the current sales price for a customer/material.
  - Uses the `SALESPRICE_0001` MCP server tool.
  - Returns list price, currency, and any existing customer-specific price.

### R4 — Discount Impact Simulation

- [x] Implement tool `simulate_order_pricing(order_data: dict, proposed_discount_pct: float) -> dict` that calls the S/4HANA sales order simulation API with a proposed discount applied.
  - Uses the `CE_SALESORDERSIMULATION_0001` MCP server tool.
  - Returns simulated net value, tax, and estimated margin impact.
  - Read-only / simulation — never commits an order.
- [x] Agent system prompt must include: "Use simulate_order_pricing to test a proposed discount before recommending it. Never recommend a discount without first simulating its margin impact."

### R5 — Billing History Retrieval

- [x] Implement tool `fetch_billing_history(customer_id: str, max_results: int = 5) -> list[dict]` that retrieves recent billing documents for a customer.
  - Uses the `CE_BILLINGDOCUMENT_0001` MCP server tool.
  - Returns billing document number, date, net value, currency.
  - Used for context: understand customer's historical deal sizes and patterns.

### R6 — Margin-Aware Discount Recommendation (Agent Reasoning)

- [x] Configure agent system prompt to:
  1. Define a minimum margin floor (configurable via environment variable `DISCOUNT_MIN_MARGIN_PCT`, default `20`).
  2. Instruct the agent to compute the margin impact of proposed discounts using simulation results.
  3. Require the agent to return a structured recommendation: suggested discount %, resulting margin %, and a plain-language rationale.
  4. Instruct the agent to flag explicitly if a proposed discount would breach the minimum margin floor.
  5. If insufficient pricing data is available, respond with a partial answer and a clear caveat — never fabricate margin data.
- [x] Agent must never write to or modify any S/4HANA record. All tool calls are read-only or simulation-only.

### R7 — Natural Language Interaction

- [x] Validate that the agent handles natural language queries such as:
  - "What discount can I offer customer C1000 on material M1234?"
  - "Is a 12% discount on this order within our margin target?"
  - "Show me the pricing conditions for customer C2000."
- [x] Ensure responses are returned in plain language suitable for a sales rep during a live negotiation.
- [x] Target response time: under 10 seconds for a complete recommendation (document as an agent system prompt note: "respond promptly — sales reps use this during live negotiations").

---

## Data Dependencies

API ORD IDs used at runtime via MCP servers generated from these specs:

- `sap.s4:apiResource:CE_SALESORDER_0001:v1` → spec: `specification/discount-strategy-agent/api-specs/CE_SALESORDER_0001.edmx`
- `sap.s4:apiResource:API_SLSPRICINGCONDITIONRECORD_SRV:v1` → spec: `specification/discount-strategy-agent/api-specs/API_SLSPRICINGCONDITIONRECORD_SRV.edmx`
- `sap.s4:apiResource:SALESPRICE_0001:v1` → spec: `specification/discount-strategy-agent/api-specs/SALESPRICE_0001.edmx`
- `sap.s4:apiResource:CE_SALESORDERSIMULATION_0001:v1` → spec: `specification/discount-strategy-agent/api-specs/CE_SALESORDERSIMULATION_0001.edmx`
- `sap.s4:apiResource:CE_BILLINGDOCUMENT_0001:v1` → spec: `specification/discount-strategy-agent/api-specs/CE_BILLINGDOCUMENT_0001.edmx`

```
MCP API: sap.s4:apiResource:CE_SALESORDER_0001:v1
MCP tool scope: read-only
Resources in scope: A_SalesOrder, A_SalesOrderItem

MCP API: sap.s4:apiResource:API_SLSPRICINGCONDITIONRECORD_SRV:v1
MCP tool scope: read-only
Resources in scope: A_SlsPrcgConditionRecord, A_SlsPrcgCndnRecdValidity

MCP API: sap.s4:apiResource:SALESPRICE_0001:v1
MCP tool scope: read-only
Resources in scope: all

MCP API: sap.s4:apiResource:CE_SALESORDERSIMULATION_0001:v1
MCP tool scope: read-only
Resources in scope: all

MCP API: sap.s4:apiResource:CE_BILLINGDOCUMENT_0001:v1
MCP tool scope: read-only
Resources in scope: A_BillingDocument, A_BillingDocumentItem
```

---

## Business Instrumentation

- [x] Implement structured logging + OpenTelemetry spans for all 5 milestones from the PRD:

  | ID | Milestone | Log on achievement | Log on miss |
  |----|-----------|-------------------|-------------|
  | M1 | Order & Pricing Data Retrieval | `M1.achieved: customer order and pricing data retrieved for customer {customer_id}` | `M1.missed: failed to retrieve order or pricing data for customer {customer_id} — check API connectivity and authorizations` |
  | M2 | Margin Analysis | `M2.achieved: margin analysis completed — proposed discount {discount_pct}% yields margin {margin_pct}%` | `M2.missed: margin analysis could not be completed — simulation API returned no result for order {order_id}` |
  | M3 | Discount Recommendation Generated | `M3.achieved: discount recommendation generated — suggested {discount_pct}% for customer {customer_id}` | `M3.missed: discount recommendation could not be generated — insufficient pricing data` |
  | M4 | Sales Rep Interaction | `M4.achieved: recommendation delivered to sales rep in {response_time_ms}ms` | `M4.missed: response exceeded latency threshold or was incomplete` |
  | M5 | Recommendation Tracked | `M5.achieved: recommendation logged for customer {customer_id}, proposed {proposed_pct}%, recommended {recommended_pct}%, margin {margin_pct}%` | `M5.missed: recommendation logging failed for customer {customer_id}` |

- [x] Verify `bootstrap(app)` is called after `app = server.build()` in `main.py`

---

## MCP Tool Integration

> Read [guidelines-agent-mcp.md](../guidelines-agent-mcp.md) for complete MCP integration patterns.

- [x] Invoke `mcp-translation-file` skill for each of the 5 API specs in `specification/discount-strategy-agent/api-specs/`, then invoke `setup-solution` to create/register MCP assets
- [x] Wire MCP tool loading in `agent.py` using `get_mcp_tools()` from the `mcp_tools` module — NEVER import directly from `sap_cloud_sdk.agentgateway`, NEVER create direct HTTP clients for SAP APIs
- [x] Add all 5 generated MCP server dependencies to `asset.yaml` under `requires` — use exact ORD IDs from generated assets
- [x] Generate `mcp-mock.json` using the `mcp-mock-config` skill after MCP translation is complete

---

## Testing

- [x] `conftest.py` only sets `IBD_TESTING=true`
- [x] Write one unit test per tool (5 tools: `fetch_sales_orders`, `fetch_pricing_conditions`, `fetch_sales_price`, `simulate_order_pricing`, `fetch_billing_history`) — run each immediately after writing
- [x] Write one integration test: end-to-end discount recommendation flow (natural language query → data retrieval → simulation → recommendation output), with mocked MCP tools and mocked LLM
- [x] Run `pytest` from `assets/discount-strategy-agent/` (no args) — if coverage < 70%, add tests until threshold met
- [x] Run `pytest` again to generate final `test_report.json`
- [x] Verify `test_report.json` exists in `assets/discount-strategy-agent/`
