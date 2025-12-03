import logging
import json
from typing import List, Dict, Any
from datetime import datetime

from langgraph.graph import StateGraph, END, START
from langgraph.types import Send

from pipeline.state.pipeline_state import OverallState, LeadState
from pipeline.agents.lead_research import create_lead_generation_agent
from pipeline.agents.deep_research import create_deep_research_agent
from pipeline.agents.outreach_agent import create_outreach_agent

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Agents (Lazy loading or global init depending on preference, here global for simplicity)
# In a real app, you might want to init these inside nodes or pass them in.
lead_agent_executor = create_lead_generation_agent()
deep_research_executor = create_deep_research_agent()
outreach_executor = create_outreach_agent()

def lead_research_node(state: OverallState):
    """
    Node to run the Lead Research Agent.
    If leads are already provided in state, it skips the search.
    """
    logger.info("--- LEAD RESEARCH NODE ---")
    
    # Flexible Execution: Check if leads already exist
    if state.get("leads") and len(state["leads"]) > 0:
        logger.info(f"Leads already provided: {len(state['leads'])}. Skipping search.")
        return {"leads": []} # No *new* leads to add, just pass through (state is preserved)

    query = state.get("query", "")
    if not query:
        logger.warning("No query provided for lead research.")
        return {"leads": []}

    try:
        # Run the agent
        result = lead_agent_executor.invoke({"input": query})
        output_str = result.get("output", "")
        logger.info(f"RAW AGENT OUTPUT: {output_str}")
        
        # Parse the JSON output from the agent
        try:
            import re
            from pipeline.database import get_db_session, create_lead, Lead
            
            json_match = re.search(r'\{.*\}', output_str, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
                data = json.loads(json_str)
                leads_data = data.get("companies", [])
                logger.info(f"Found {len(leads_data)} leads.")
                
                # Save leads to database
                session = get_db_session()
                saved_leads = []
                try:
                    for lead_data in leads_data:
                        # Check if lead already exists (by domain or email)
                        existing_lead = None
                        if lead_data.get("domain"):
                            existing_lead = session.query(Lead).filter(Lead.domain == lead_data["domain"]).first()
                        
                        if not existing_lead:
                            # Prepare lead object
                            new_lead_data = {
                                "lead_id": f"lead_{lead_data.get('domain', 'unknown')}_{datetime.utcnow().timestamp()}",
                                "name": lead_data.get("name", "Unknown"),
                                "domain": lead_data.get("domain"),
                                "website": lead_data.get("website"),
                                "industry": lead_data.get("industry"),
                                "location": lead_data.get("location"),
                                "extra_info": lead_data.get("description"),
                                "email": lead_data.get("contact", {}).get("email"),
                                "contact_person": lead_data.get("contact", {}).get("person"),
                                "contact_title": lead_data.get("contact", {}).get("title"),
                                "email_verified": lead_data.get("contact", {}).get("verified", False),
                                "pipeline_status": "researched",
                                "source_query": query
                            }
                            # Create lead
                            created_lead = create_lead(session, new_lead_data)
                            # Add ID to the dictionary we return, so downstream nodes have it
                            lead_data["id"] = created_lead.id
                            saved_leads.append(lead_data)
                        else:
                            # Use existing lead
                            lead_data["id"] = existing_lead.id
                            saved_leads.append(lead_data)
                            
                except Exception as e:
                    logger.error(f"Error saving leads to DB: {e}")
                finally:
                    session.close()
                
                return {"leads": saved_leads}
            else:
                logger.warning("Could not parse JSON from agent output.")
                return {"leads": []}
        except json.JSONDecodeError:
            logger.error("Failed to decode JSON from agent output.")
            return {"leads": []}
            
    except Exception as e:
        logger.error(f"Error in lead research node: {e}")
        return {"leads": []}

def deep_research_node(state: LeadState):
    """
    Node to run Deep Research for a single lead.
    """
    logger.info(f"--- DEEP RESEARCH NODE for {state.get('company_name')} ---")
    
    domain = state.get("domain")
    company_name = state.get("company_name")
    
    if not domain:
        logger.warning(f"No domain for {company_name}, skipping deep research.")
        return {"research_data": {}, "status": "failed", "error": "No domain provided"}

    try:
        # Construct input for the agent
        agent_input = f"Research company: {company_name} ({domain})"
        
        result = deep_research_executor.invoke({"input": agent_input})
        output_str = result.get("output", "")
        
        # Parse JSON output
        try:
            import re
            json_match = re.search(r'\{.*\}', output_str, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
                research_data = json.loads(json_str)
                return {"research_data": research_data, "status": "researched"}
            else:
                return {"research_data": {}, "status": "failed", "error": "Parse error"}
        except Exception:
            return {"research_data": {}, "status": "failed", "error": "Parse error"}

    except Exception as e:
        logger.error(f"Error in deep research for {company_name}: {e}")
        return {"research_data": {}, "status": "failed", "error": str(e)}

def outreach_node(state: LeadState):
    """
    Node to generate outreach email.
    """
    logger.info(f"--- OUTREACH NODE for {state.get('company_name')} ---")
    
    product_description = state.get("lead_info", {}).get("product_description", "") 
    
    research_data = state.get("research_data", {})
    lead_info = state.get("lead_info", {})
    lead_id = lead_info.get("id") # Get ID from lead info
    
    try:
        agent_input = (
            f"Generate email for {state.get('company_name')}.\n"
            f"Research: {json.dumps(research_data)}\n"
            f"Product: {product_description}"
        )
        
        result = outreach_executor.invoke({
            "input": agent_input,
            "research_data": json.dumps(research_data),
            "product_description": product_description,
            "lead_info": json.dumps(lead_info),
            "lead_id": lead_id # Pass lead_id to agent/tools
        })
        
        email_content = result.get("output", "")
        return {"outreach_email": email_content, "status": "completed"}
        
    except Exception as e:
        logger.error(f"Error in outreach for {state.get('company_name')}: {e}")
        return {"outreach_email": None, "status": "failed", "error": str(e)}

# Define the Lead Processing Subgraph
lead_workflow = StateGraph(LeadState)
lead_workflow.add_node("deep_research_node", deep_research_node)
lead_workflow.add_node("outreach_node", outreach_node)

lead_workflow.add_edge(START, "deep_research_node")
lead_workflow.add_edge("deep_research_node", "outreach_node")
lead_workflow.add_edge("outreach_node", END)

# Compile the subgraph
lead_processor = lead_workflow.compile()

def map_leads(state: OverallState):
    """
    Mapper function to create parallel tasks for each lead.
    """
    leads = state.get("leads", [])
    product_description = state.get("product_description", "")
    
    tasks = []
    for lead in leads:
        # Create the initial LeadState for each branch
        task_state = LeadState(
            company_name=lead.get("name", "Unknown"),
            domain=lead.get("domain", ""),
            lead_info={**lead, "product_description": product_description}, # Inject product desc here
            research_data={},
            outreach_email=None,
            status="processing",
            error=None
        )
        # Send to the subgraph node
        tasks.append(Send("process_lead", task_state))
    
    return tasks

# Define the Main Graph
workflow = StateGraph(OverallState)

# Add Nodes
workflow.add_node("lead_research_node", lead_research_node)
workflow.add_node("process_lead", lead_processor)

# Add Edges
workflow.add_edge(START, "lead_research_node")
workflow.add_conditional_edges("lead_research_node", map_leads, ["process_lead"])
workflow.add_edge("process_lead", END)

# Compile
app = workflow.compile()
