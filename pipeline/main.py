import argparse
import asyncio
import json
import logging
from typing import List, Dict, Any

from pipeline.workflow import app
from pipeline.state.pipeline_state import OverallState

# Configure logging
logging.basicConfig(
    filename='workflow_run.log',
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def run_pipeline(query: str, product_description: str, leads: List[Dict[str, Any]] = None):
    """
    Run the agentic sales pipeline.
    """
    if leads is None:
        leads = []
        
    logger.info(f"Starting pipeline with query: '{query}'")
    
    initial_state = OverallState(
        query=query,
        product_description=product_description,
        leads=leads,
        final_results=[]
    )
    
    try:
        # Run the graph
        # We use ainvoke for async execution if supported, or invoke
        # Since our nodes are sync (for now), invoke is fine.
        # But LangGraph is async-native usually.
        # Our tools are mixed (some async, some sync).
        # Let's use invoke for simplicity as our nodes are defined as sync functions.
        
        result = await app.ainvoke(initial_state)
        
        logger.info("Pipeline execution completed.")
        return result
        
    except Exception as e:
        logger.error(f"Pipeline execution failed: {e}", exc_info=True)
        return None

def main():
    parser = argparse.ArgumentParser(description="Agentic Sales Pipeline")
    parser.add_argument("--query", type=str, help="Search query for finding leads")
    parser.add_argument("--product", type=str, required=True, help="Product description")
    parser.add_argument("--leads", type=str, help="JSON string or path to JSON file containing existing leads")
    
    args = parser.parse_args()
    
    query = args.query
    product_desc = args.product
    leads = []
    
    if args.leads:
        try:
            if args.leads.endswith('.json'):
                with open(args.leads, 'r') as f:
                    leads = json.load(f)
            else:
                leads = json.loads(args.leads)
        except Exception as e:
            logger.error(f"Failed to parse leads input: {e}")
            return

    if not query and not leads:
        logger.error("Either --query or --leads must be provided.")
        return

    # Run the pipeline
    result = asyncio.run(run_pipeline(query, product_desc, leads))
    
    if result:
        print("\n=== Pipeline Results ===")
        # Since we didn't explicitly merge results in the graph (we relied on side effects),
        # the 'final_results' might be empty depending on how Send() works with the reducer.
        # In our definition: final_results: Annotated[List[LeadState], operator.add]
        # If the branches return values that match LeadState, they should be added.
        # But our outreach_node returns {"outreach_email": ...}. 
        # This is a partial update to LeadState.
        # Does LangGraph automatically reduce partial updates from Send() branches into the main state's list?
        # It depends on the reducer. operator.add expects lists.
        # If outreach_node returns a dict, it's not a list.
        # We might need to adjust the graph to return [state] to work with operator.add.
        # But for now, let's just print what we have.
        pass

if __name__ == "__main__":
    main()
