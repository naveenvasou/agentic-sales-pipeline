from typing import Dict, Any, Optional, List, TypedDict, Annotated
import operator

class LeadState(TypedDict):
    """State for a single lead processing"""
    company_name: str
    domain: str
    lead_info: Dict[str, Any]  # Raw lead data
    research_data: Annotated[Dict[str, Any], lambda x, y: y]  # Deep research results (overwrite)
    outreach_email: Annotated[Optional[str], lambda x, y: y]  # Generated email
    status: Annotated[str, lambda x, y: y]  # processing, completed, failed
    error: Annotated[Optional[str], lambda x, y: y]

class OverallState(TypedDict):
    """Global state for the pipeline"""
    query: str
    product_description: str
    leads: Annotated[List[Dict[str, Any]], operator.add]  # List of leads found
    final_results: Annotated[List[LeadState], operator.add] # Collected results from parallel processing