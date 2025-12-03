import pytest
from unittest.mock import MagicMock, patch
from pipeline.workflow import app, OverallState, LeadState

# Mock the agents to avoid real API calls
@pytest.fixture
def mock_agents():
    with patch('pipeline.workflow.lead_agent_executor') as mock_lead, \
         patch('pipeline.workflow.deep_research_executor') as mock_deep, \
         patch('pipeline.workflow.outreach_executor') as mock_outreach:
        
        # Setup mock returns
        mock_lead.invoke.return_value = {
            "output": '{"companies": [{"name": "TestCorp", "domain": "testcorp.com"}]}'
        }
        
        mock_deep.invoke.return_value = {
            "output": '{"key_insights": ["Great company"], "summary": "Good"}'
        }
        
        mock_outreach.invoke.return_value = {
            "output": "Subject: Hello\n\nBody: Buy our stuff."
        }
        
        yield mock_lead, mock_deep, mock_outreach

def test_workflow_execution(mock_agents):
    """Test the full workflow execution with mocks"""
    mock_lead, mock_deep, mock_outreach = mock_agents
    
    initial_state = OverallState(
        query="Find AI companies",
        product_description="We sell AI chips",
        leads=[],
        final_results=[]
    )
    
    # Run the graph
    # Note: app.invoke might return the final state, but since we have parallel branches 
    # that don't merge back explicitly in my simple design, we might check side effects or intermediate steps.
    # However, for this test, we just want to ensure no exceptions and mocks are called.
    
    result = app.invoke(initial_state)
    
    # Verify Lead Agent was called
    mock_lead.invoke.assert_called_once()
    
    # Verify Deep Research was called (once for the one lead found)
    mock_deep.invoke.assert_called_once()
    
    # Verify Outreach was called
    mock_outreach.invoke.assert_called_once()
    
    print("Workflow executed successfully!")

def test_flexible_execution_with_existing_leads(mock_agents):
    """Test skipping lead research when leads are provided"""
    mock_lead, mock_deep, mock_outreach = mock_agents
    
    initial_state = OverallState(
        query="Find AI companies",
        product_description="We sell AI chips",
        leads=[{"name": "ExistingCorp", "domain": "existing.com"}],
        final_results=[]
    )
    
    result = app.invoke(initial_state)
    
    # Lead agent should NOT be called
    mock_lead.invoke.assert_not_called()
    
    # Deep research SHOULD be called for the existing lead
    mock_deep.invoke.assert_called_once()
    
    # Outreach SHOULD be called
    mock_outreach.invoke.assert_called_once()
    
    print("Flexible execution verified!")

if __name__ == "__main__":
    # Manually run tests if executed as script
    # We need to setup the mocks manually if running as script without pytest
    pass
