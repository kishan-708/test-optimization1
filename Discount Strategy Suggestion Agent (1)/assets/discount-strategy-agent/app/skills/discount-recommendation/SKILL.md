---
name: discount-recommendation
description: Step-by-step instructions for generating margin-safe discount recommendations for sales reps based on SAP S/4HANA pricing and order data.
allowed-tools:
  - list_salesorder_for_sap_self
  - list_a_slsprcgconditionrecord
  - action_retrievesalesprice_on_sap_self_salespricetype
  - create_salesorder_for_sap_self
  - list_salesorderitempricingelement_for_sap_self
  - list_billingdocument_for_sap_self
---

# Discount Recommendation Skill

Follow these steps in order to generate a discount recommendation.

## Step 1 — Gather Customer Context

1. Call `list_salesorder_for_sap_self` with a filter on `SoldToParty` equal to the customer ID to retrieve recent order history (use `$top=10`).
2. Call `list_billingdocument_for_sap_self` with a filter on `SoldToParty` equal to the customer ID to understand historical deal sizes (use `$top=10`).
3. Note the customer's typical order value and any patterns in past pricing.

## Step 2 — Retrieve Pricing Baseline

1. Call `action_retrievesalesprice_on_sap_self_salespricetype` with the customer ID, material ID, and sales organization to retrieve the current sales price.
2. Call `list_a_slsprcgconditionrecord` with the customer ID and material ID to retrieve any existing pricing condition records (list price, customer-specific discounts, validity).
3. Identify the current list price and any active customer-specific discount already applied.

## Step 3 — Simulate Discount Impact

1. Call `create_salesorder_for_sap_self` on the simulation service with the customer ID, material ID, sales organization, and proposed discount percentage applied as a condition. This returns `TotalNetAmount` and `TransactionCurrency` for the simulated order.
2. After the simulation call, call `list_salesorderitempricingelement_for_sap_self` filtered on the returned `SalesOrder` to retrieve the pricing condition elements. Look for:
   - The cost condition (typically `ConditionType=VPRS`) as the cost basis.
   - The net value condition (typically `ConditionType=NETWR` or the total condition amount).
3. Compute the estimated margin from the retrieved condition amounts:
   - Margin % = (Net Value − Cost) / Net Value × 100
   - If the VPRS cost condition is absent, use the minimum margin floor as a conservative lower bound and state: "Cost data unavailable — margin estimate uses the floor as a lower bound."
4. Compare the simulated margin against the minimum margin floor (`DISCOUNT_MIN_MARGIN_PCT`, default 20%).

## Step 4 — Generate Recommendation

Formulate a recommendation with this structure:

```
Suggested discount: X%
Resulting margin: Y%
Rationale: <plain language explanation>
```

### Margin Guardrail Rules

- If simulated margin ≥ margin floor → recommend the proposed discount and state the margin derived from the retrieved pricing elements.
- If simulated margin < margin floor → do NOT recommend the proposed discount. Instead:
  - Calculate the maximum discount that keeps margin at the floor.
  - State: "A X% discount would reduce margin to Y%, below the Z% floor. The maximum safe discount is W%."
- If pricing data is insufficient → respond with a partial answer: "I was unable to retrieve full pricing data for this customer/material combination. Please verify the inputs and try again, or consult the pricing team."

## Step 5 — Respond to the Sales Rep

- Use plain, direct language suitable for a live negotiation.
- Always include: suggested discount %, resulting margin % (from retrieved pricing elements), and a one-sentence rationale.
- Keep the response under 100 words unless the rep asks for elaboration.
