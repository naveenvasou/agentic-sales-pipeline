import operator
from typing import Annotated, Optional, TypedDict
from langgraph.graph import StateGraph, END, START
from pipeline.state.pipeline_state import LeadState

# Define a simple test node that updates the state
def update_status_node(state: LeadState):
    print("Updating status...")
    return {"status": "completed", "error": None}

def test_state_definition():
    # 1. Setup the graph with LeadState
    workflow = StateGraph(LeadState)
    workflow.add_node("update_node", update_status_node)
    workflow.add_edge(START, "update_node")
    workflow.add_edge("update_node", END)
    
    app = workflow.compile()
    
    # 2. Define initial state
    initial_state = LeadState(
        company_name="TestCorp",
        domain="test.com",
        lead_info={},
        research_data={},
        outreach_email=None,
        status="processing",
        error=None
    )
    
    # 3. Run the graph
    print("Running state update test...")
    try:
        result = app.invoke(initial_state)
        print("Result:", result)
        print("SUCCESS: State updated without InvalidUpdateError.")
    except Exception as e:
        print(f"FAILURE: {e}")

if __name__ == "__main__":
    test_state_definition()
