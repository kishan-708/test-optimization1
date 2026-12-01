"""
Unit tests for agent tools — one per logical tool, using mock MCP responses.
All external systems (AI Core, MCP servers, SAP APIs) are mocked.
Tests run offline; IBD_TESTING=1 is set in conftest.py.
"""
import json
import os
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


# ---------------------------------------------------------------------------
# Helper: get tool names from mcp-mock.json
# ---------------------------------------------------------------------------
def _load_mock_tools():
    """Load tool names from mcp-mock.json."""
    mock_file = os.path.join(os.path.dirname(__file__), "..", "mcp-mock.json")
    with open(mock_file) as f:
        data = json.load(f)
    tools = {}
    for server_slug, server in data["servers"].items():
        for tool_name, tool_def in server["tools"].items():
            tools[tool_name] = {
                "server": server_slug,
                "description": tool_def["description"],
                "mock_response": tool_def["mock_response"],
            }
    return tools


MOCK_TOOLS = _load_mock_tools()


# ---------------------------------------------------------------------------
# Tool 1: fetch_sales_orders (list_salesorder_for_sap_self)
# ---------------------------------------------------------------------------
class TestFetchSalesOrders:
    """Tests for the sales order retrieval tool."""

    def test_sales_order_tool_exists_in_mock(self):
        """Verify the sales order list tool is present in mock config."""
        assert "list_salesorder_for_sap_self" in MOCK_TOOLS, \
            "list_salesorder_for_sap_self missing from mcp-mock.json"

    def test_sales_order_mock_response_structure(self):
        """Verify mock response has expected sales order fields."""
        mock_resp = MOCK_TOOLS["list_salesorder_for_sap_self"]["mock_response"]
        assert "results" in mock_resp
        assert len(mock_resp["results"]) > 0
        first = mock_resp["results"][0]
        assert "SalesOrder" in first
        assert "SoldToParty" in first

    def test_get_sales_order_by_key_exists(self):
        """Verify read-by-key tool is present."""
        assert "get_salesorder_for_sap_self" in MOCK_TOOLS

    def test_get_sales_order_mock_is_single_object(self):
        """Verify get-by-key returns a single object, not a list."""
        mock_resp = MOCK_TOOLS["get_salesorder_for_sap_self"]["mock_response"]
        assert "SalesOrder" in mock_resp
        assert "results" not in mock_resp


# ---------------------------------------------------------------------------
# Tool 2: fetch_pricing_conditions (list_a_slsprcgconditionrecord)
# ---------------------------------------------------------------------------
class TestFetchPricingConditions:
    """Tests for the pricing condition record retrieval tool."""

    def test_pricing_condition_list_tool_exists(self):
        """Verify pricing condition record list tool is present."""
        assert "list_a_slsprcgconditionrecord" in MOCK_TOOLS

    def test_pricing_condition_mock_response_structure(self):
        """Verify mock response contains condition record fields."""
        mock_resp = MOCK_TOOLS["list_a_slsprcgconditionrecord"]["mock_response"]
        assert "results" in mock_resp
        first = mock_resp["results"][0]
        assert "ConditionRecord" in first or "ConditionType" in first

    def test_pricing_condition_validity_tool_exists(self):
        """Verify condition validity tool is present."""
        assert "list_a_slsprcgcndnrecdvalidity" in MOCK_TOOLS

    def test_pricing_condition_get_by_key_exists(self):
        """Verify read-by-key exists for condition records."""
        assert "get_a_slsprcgconditionrecord" in MOCK_TOOLS


# ---------------------------------------------------------------------------
# Tool 3: fetch_sales_price (action_retrievesalesprice_on_sap_self_salespricetype)
# ---------------------------------------------------------------------------
class TestFetchSalesPrice:
    """Tests for sales price retrieval tool."""

    def test_sales_price_action_tool_exists(self):
        """Verify sales price action tool is present."""
        assert "action_retrievesalesprice_on_sap_self_salespricetype" in MOCK_TOOLS

    def test_sales_price_mock_has_price_fields(self):
        """Verify mock response contains price-related fields."""
        mock_resp = MOCK_TOOLS["action_retrievesalesprice_on_sap_self_salespricetype"]["mock_response"]
        # Should have at least one price-related field
        has_price = any(k in mock_resp for k in ["SalesPrice", "Currency", "SoldToParty", "Material"])
        assert has_price, f"No price fields in mock response: {mock_resp}"

    def test_get_salesprice_list_tool_exists(self):
        """Verify salesprice list tool exists as alternative."""
        assert "get_salesprice_for_sap_self" in MOCK_TOOLS


# ---------------------------------------------------------------------------
# Tool 4: simulate_order_pricing (create_salesorder_for_sap_self on simulation API)
# ---------------------------------------------------------------------------
class TestSimulateOrderPricing:
    """Tests for order pricing simulation tool."""

    def test_simulation_list_tool_exists(self):
        """Verify sales order list tool in simulation API is present."""
        assert "list_salesorder_for_sap_self" in MOCK_TOOLS

    def test_simulation_pricing_element_tool_exists(self):
        """Verify pricing element read tool exists for simulation result extraction."""
        assert "list_salesorderpricingelement_for_sap_self" in MOCK_TOOLS or \
               "list_salesorderitempricingelement_for_sap_self" in MOCK_TOOLS

    def test_simulation_item_tool_exists(self):
        """Verify sales order item read tool is available for simulation."""
        assert "list_salesorderitem_for_sap_self" in MOCK_TOOLS

    def test_simulation_create_tool_exists(self):
        """Verify create (simulate) tool is available."""
        assert "create_salesorder_for_sap_self" in MOCK_TOOLS


# ---------------------------------------------------------------------------
# Tool 5: fetch_billing_history (list_billingdocument_for_sap_self)
# ---------------------------------------------------------------------------
class TestFetchBillingHistory:
    """Tests for billing document history retrieval tool."""

    def test_billing_document_list_tool_exists(self):
        """Verify billing document list tool is present."""
        assert "list_billingdocument_for_sap_self" in MOCK_TOOLS

    def test_billing_document_mock_response_structure(self):
        """Verify mock response has billing document fields."""
        mock_resp = MOCK_TOOLS["list_billingdocument_for_sap_self"]["mock_response"]
        assert "results" in mock_resp
        first = mock_resp["results"][0]
        assert "BillingDocument" in first
        assert "TotalNetAmount" in first

    def test_billing_document_get_by_key_exists(self):
        """Verify get-by-key billing tool exists."""
        assert "get_billingdocument_for_sap_self" in MOCK_TOOLS

    def test_billing_document_item_tool_exists(self):
        """Verify billing document item tool exists for line-item detail."""
        assert "list_billingdocumentitem_for_sap_self" in MOCK_TOOLS


# ---------------------------------------------------------------------------
# Mock config integrity tests
# ---------------------------------------------------------------------------
class TestMockConfig:
    """Tests verifying the mcp-mock.json structure is valid."""

    def test_all_5_servers_present(self):
        """Verify all 5 MCP servers are in mock config."""
        mock_file = os.path.join(os.path.dirname(__file__), "..", "mcp-mock.json")
        data = json.load(open(mock_file))
        assert data["metadata"]["total_servers"] == 5
        expected_servers = [
            "sap-s4-ce-salesorder-0001",
            "sap-s4-slspricingconditionrecord-srv",
            "sap-s4-salesprice-0001",
            "sap-s4-ce-salesordersimulation-0001",
            "sap-s4-ce-billingdocument-0001",
        ]
        for s in expected_servers:
            assert s in data["servers"], f"Server '{s}' missing from mcp-mock.json"

    def test_total_tools_positive(self):
        """Verify at least 10 tools are registered across all servers."""
        mock_file = os.path.join(os.path.dirname(__file__), "..", "mcp-mock.json")
        data = json.load(open(mock_file))
        assert data["metadata"]["total_tools"] >= 10

    def test_all_tools_have_mock_response(self):
        """Verify every tool has a non-empty mock_response."""
        for name, tool in MOCK_TOOLS.items():
            assert tool["mock_response"] is not None, f"Tool '{name}' has None mock_response"
            assert tool["mock_response"] != {}, f"Tool '{name}' has empty mock_response"
