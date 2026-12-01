# Discount Strategy Suggestion Agent

## Business challenge

Sales representatives lack real-time, margin-aware guidance when applying discounts to customer orders. Without contextual intelligence, reps either over-discount (eroding margins) or under-discount (losing deals). The agent should analyze customer order history, current pricing conditions, and margin targets from SAP S/4HANA Cloud Public Edition and deliver actionable discount recommendations at the point of negotiation.

## Business Goals & Success Criteria

| Metric | Baseline | Target | Timeline | Process / Capability | Source |
|--------|----------|--------|----------|----------------------|--------|
| Average deal margin | ~20% | ~22–23% (+2–3 pp) | 1 year post go-live | Sales Price Calculation / Discount Strategy | user |

## Key Milestones

1. **Order & Pricing Data Retrieval** — Agent successfully reads customer sales orders and active pricing conditions from SAP S/4HANA Cloud Public Edition via OData APIs.
2. **Margin Analysis** — Agent computes expected margin impact of a proposed discount against the customer's order value and product cost data.
3. **Discount Recommendation Generated** — Agent produces a contextualized discount recommendation with reasoning (e.g., suggested %, rationale, margin impact) presented to the sales rep.
4. **Sales Rep Interaction** — Sales rep queries the agent in natural language and receives a recommendation within seconds during an active negotiation.
5. **Recommendation Tracked** — Discount recommendations and outcomes (accepted/rejected) are logged for future fine-tuning and reporting.

## Business Architecture (RBA)

### End-to-End Process

Lead to Cash

### Process Hierarchy

```
Lead to Cash
└── Order to Fulfill (generic)
    └── Manage customer orders and contracts (generic) [BPS-361]
        └── Manage customer orders
```

### Summary

The discount recommendation challenge maps to the Lead to Cash E2E, specifically Sales Price Calculation and Sales Order Management in SAP S/4HANA Cloud Public Edition, where margin-aware pricing strategy and order-level discount application intersect.

## Fit Gap Analysis

| Requirement (business) | Standard asset(s) found | API ORD ID | MCP Server ORD ID | MCP Server Version | Webhook API ORD ID | Data Product ORD ID | Gap? | Notes / assumptions |
|------------------------|------------------------|------------|-------------------|--------------------|--------------------|---------------------|------|---------------------|
| Read customer sales orders | SAP S/4HANA Cloud Public Edition — Sales Order Management (SC1001) | `sap.s4:apiResource:CE_SALESORDER_0001:v1` | — | — | — | — | No | Cloud API available |
| Retrieve active pricing conditions / discounts | SAP S/4HANA Cloud Public Edition — Sales Price Calculation (SC1036) | `sap.s4:apiResource:API_SLSPRICINGCONDITIONRECORD_SRV:v1` | — | — | — | — | No | OData v2 pricing condition record API |
| Retrieve sales prices | SAP S/4HANA Cloud Public Edition — Sales Price Planning & Definition (SC1044) | `sap.s4:apiResource:SALESPRICE_0001:v1` | — | — | — | — | No | Sales Price Retrieve API |
| Simulate order pricing with proposed discount | SAP S/4HANA Cloud Public Edition — Sales Price Calculation (SC1036) | `sap.s4:apiResource:CE_SALESORDERSIMULATION_0001:v1` | — | — | — | — | No | Order simulation before commit |
| Margin-aware discount recommendation (AI reasoning) | No standard SAP product covers AI-driven contextual discount advice | — | — | — | — | — | Yes | Custom AI agent required; no MCP server available — agent will call OData APIs directly |
| Billing history for customer discount patterns | SAP S/4HANA Cloud Public Edition | `sap.s4:apiResource:CE_BILLINGDOCUMENT_0001:v1` | — | — | — | — | No | Historical billing context |

### Key findings

- SAP S/4HANA Cloud Public Edition natively covers Sales Order Management, Sales Price Calculation, Rebate Management, and Contract Monitoring — all required data sources are available.
- None of the relevant S/4HANA APIs have pre-built MCP servers in the customer landscape; the agent will consume OData APIs directly via HTTP tooling.
- APIs flagged unavailable (Sales Price and Discount List, Pricing Service, Margin Health Indicators, Sales Quote) are not available in the customer landscape and are excluded.
- The AI reasoning layer (margin impact computation + contextual discount suggestion) is a genuine gap requiring a custom Python AI agent.
- Sales Order Simulation API (`CE_SALESORDERSIMULATION_0001`) enables the agent to test discount scenarios without committing changes, which is a key design advantage.

## Recommendations

### Discount Strategy Suggestion AI Agent

#### Executive Summary

Custom Python AI agent consuming S/4HANA OData APIs for margin-aware discount advice.

#### Recommended Solution

Build a pro-code Python AI agent (A2A protocol) that integrates with SAP S/4HANA Cloud Public Edition via OData APIs. The agent retrieves customer order history, active pricing conditions, and sales prices, then applies LLM reasoning to generate contextual discount recommendations that stay within margin guardrails defined by the business. Sales reps interact with the agent in natural language during negotiation.

#### Recommended solution category

AI Agent

#### Intent fit

88%
