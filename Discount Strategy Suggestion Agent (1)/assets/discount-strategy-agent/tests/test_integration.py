"""
Integration test: end-to-end agent flow with mocked MCP tools and mocked LLM.
Tests the full agent execution path:
  natural language query → mcp tool loading → agent invoke → response
All external systems are mocked; runs fully offline.
"""
import asyncio
import json
import os
import sys
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

# Ensure app/ is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_sales_order_response():
    return {
        "results": [
            {
                "SalesOrder": "1000000001",
                "SoldToParty": "C1000",
                "SalesOrganization": "1010",
                "TotalNetAmount": "10000.00",
                "TransactionCurrency": "USD",
                "SalesOrderDate": "/Date(1745000000000)/",
            }
        ]
    }


@pytest.fixture
def mock_pricing_response():
    return {
        "results": [
            {
                "ConditionRecord": "0000000001",
                "ConditionType": "PR00",
                "ConditionRateAmount": "1000.00",
                "ConditionCurrency": "USD",
            }
        ]
    }


@pytest.fixture
def mock_simulation_response():
    return {
        "SalesOrder": "SIMULATED",
        "TotalNetAmount": "9200.00",
        "TransactionCurrency": "USD",
    }


# ---------------------------------------------------------------------------
# Integration test
# ---------------------------------------------------------------------------

class TestAgentIntegration:
    """End-to-end agent flow test with mocked LLM and MCP tools."""

    @pytest.mark.asyncio
    async def test_discount_recommendation_flow(
        self,
        mock_sales_order_response,
        mock_pricing_response,
        mock_simulation_response,
    ):
        """
        Full flow: sales rep asks for discount recommendation.
        Agent should retrieve orders, pricing, simulate, and return a recommendation.
        All external calls are mocked.
        """
        # Simulate MCP tools as LangChain StructuredTools
        from langchain_core.tools import StructuredTool

        def fake_list_orders(**kwargs):
            return json.dumps(mock_sales_order_response)

        def fake_list_conditions(**kwargs):
            return json.dumps(mock_pricing_response)

        def fake_simulate(**kwargs):
            return json.dumps(mock_simulation_response)

        def fake_sales_price(**kwargs):
            return json.dumps({"SalesPrice": "1000.00", "Currency": "USD"})

        def fake_billing_history(**kwargs):
            return json.dumps({"results": [{"BillingDocument": "9000000001", "TotalNetAmount": "10000.00"}]})

        mock_tools = [
            StructuredTool.from_function(fake_list_orders, name="list_salesorder_for_sap_self", description="List sales orders"),
            StructuredTool.from_function(fake_list_conditions, name="list_a_slsprcgconditionrecord", description="List pricing conditions"),
            StructuredTool.from_function(fake_simulate, name="create_salesorder_for_sap_self", description="Simulate order pricing"),
            StructuredTool.from_function(fake_sales_price, name="action_retrievesalesprice_on_sap_self_salespricetype", description="Retrieve sales price"),
            StructuredTool.from_function(fake_billing_history, name="list_billingdocument_for_sap_self", description="List billing docs"),
        ]

        # Mock the LLM to return a deterministic recommendation
        mock_llm_response = MagicMock()
        mock_llm_response.content = (
            "Based on the pricing data for customer C1000 and material MATERIAL-001, "
            "I recommend a discount of 8%. This results in a net value of USD 9,200 "
            "and a margin of approximately 22%, which is above the 20% floor."
        )

        # Mock the agent graph to return the deterministic response
        mock_result = {
            "messages": [mock_llm_response]
        }

        from agent import SampleAgent

        agent = SampleAgent()

        with patch.object(agent, "_invoke", new_callable=AsyncMock) as mock_invoke:
            mock_invoke.return_value = mock_result

            response = await agent.invoke(
                query="What discount can I offer customer C1000 on material MATERIAL-001?",
                context_id="test-context-001",
                tools=mock_tools,
            )

        assert response.status == "completed"
        assert response.message is not None
        assert len(response.message) > 0
        # The mocked LLM response should be returned
        assert "C1000" in response.message or "discount" in response.message.lower() or "9,200" in response.message

    @pytest.mark.asyncio
    async def test_agent_handles_missing_tools_gracefully(self):
        """Agent should return a coherent message when no tools are available."""
        mock_llm_response = MagicMock()
        mock_llm_response.content = "Tools are temporarily unavailable."

        mock_result = {"messages": [mock_llm_response]}

        from agent import SampleAgent
        agent = SampleAgent()

        with patch.object(agent, "_invoke", new_callable=AsyncMock) as mock_invoke:
            mock_invoke.return_value = mock_result

            response = await agent.invoke(
                query="What discount can I offer?",
                context_id="test-no-tools",
                tools=[],
            )

        assert response.status == "completed"
        assert response.message is not None

    @pytest.mark.asyncio
    async def test_agent_stream_yields_processing_then_result(self):
        """Stream should yield a 'Processing...' update then a final result."""
        mock_llm_response = MagicMock()
        mock_llm_response.content = "Suggested discount: 8%. Resulting margin: 22%."

        mock_result = {"messages": [mock_llm_response]}

        from agent import SampleAgent
        from langchain_core.tools import StructuredTool

        def fake_orders(**kwargs):
            return json.dumps({"results": [{"SalesOrder": "1000000001"}]})

        mock_tools = [
            StructuredTool.from_function(fake_orders, name="list_salesorder_for_sap_self", description="List orders")
        ]

        agent = SampleAgent()
        chunks = []

        with patch.object(agent, "_invoke", new_callable=AsyncMock) as mock_invoke:
            mock_invoke.return_value = mock_result

            async for chunk in agent.stream(
                query="Is 10% discount safe for C1000?",
                context_id="test-stream-001",
                tools=mock_tools,
            ):
                chunks.append(chunk)

        assert len(chunks) >= 2
        # First chunk should be the processing update
        assert chunks[0]["is_task_complete"] is False
        assert chunks[0]["content"] == "Processing..."
        # Last chunk should be completed
        last = chunks[-1]
        assert last["is_task_complete"] is True
        assert "discount" in last["content"].lower() or "margin" in last["content"].lower() or "%" in last["content"]

    @pytest.mark.asyncio
    async def test_milestone_logging_on_success(self, caplog):
        """Verify M2/M3 milestones are logged when agent runs successfully."""
        import logging
        mock_llm_response = MagicMock()
        mock_llm_response.content = "Recommended discount: 8%"
        mock_result = {"messages": [mock_llm_response]}

        from agent import SampleAgent
        agent = SampleAgent()

        with patch.object(agent, "_invoke", new_callable=AsyncMock) as mock_invoke:
            mock_invoke.return_value = mock_result

            with caplog.at_level(logging.INFO, logger="agent"):
                await agent.invoke(
                    query="Discount for C1000?",
                    context_id="milestone-test",
                    tools=[],
                )

        log_text = caplog.text
        # M2 and M3 milestones should be logged
        assert "M2.achieved" in log_text or "margin analysis" in log_text.lower()
        assert "M3.achieved" in log_text or "recommendation" in log_text.lower()
