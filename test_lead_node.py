import sys
import os
import logging
import json

# Configure logging to show info
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Add the project root to sys.path
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from pipeline.workflow import lead_research_node
from pipeline.database import init_database, get_db_session, Lead

def test_lead_node():
    print("\n--- STARTING LEAD NODE TEST ---")
    
    # 1. Initialize Database
    print("1. Initializing Database...")
    init_database()
    
    # 2. Define Test State
    print("2. Preparing Test State...")
    state = {
        "query": "Find a major fintech company in Bangalore like Razorpay",
        "leads": []
    }
    
    # 3. Run the Node
    print(f"3. Running lead_research_node with query: '{state['query']}'...")
    try:
        result = lead_research_node(state)
        print("   Node execution completed.")
        print(f"   RAW AGENT OUTPUT:\n{result.get('output', 'No output key found')}\n   -------------------")
        # Also try to access the raw result from the executor if possible, but lead_research_node returns a dict.
        # We might need to modify workflow.py to return the raw output if we want to see it there, 
        # but for now let's see if 'output' is in the result (it's not, result is just {'leads': ...}).
        
        # Wait, lead_research_node returns {"leads": [...]}. It swallows the raw output.
        # I need to modify workflow.py to log the raw output or return it for debugging.
        # Or I can just rely on the logs I see in the terminal if I enable debug logging.
    except Exception as e:
        print(f"   ERROR executing node: {e}")
        return

    # 4. Analyze Results
    leads_output = result.get("leads", [])
    print(f"4. Node returned {len(leads_output)} leads.")
    
    if len(leads_output) > 0:
        print(f"   Sample Lead: {leads_output[0].get('name')} ({leads_output[0].get('domain')})")
    else:
        print("   WARNING: No leads returned by agent.")

    # 5. Verify Database Persistence
    print("5. Verifying Database Content...")
    session = get_db_session()
    try:
        db_leads = session.query(Lead).all()
        print(f"   Total Leads in DB: {len(db_leads)}")
        
        if len(db_leads) > 0:
            print("\n   Saved Leads:")
            for lead in db_leads:
                print(f"   - ID: {lead.id} | Name: {lead.name} | Domain: {lead.domain} | Email: {lead.email}")
                
            # Verify match
            if any(l.domain == leads_output[0].get('domain') for l in db_leads if leads_output):
                print("\n   SUCCESS: Test lead was found in the database!")
            else:
                print("\n   WARNING: Returned lead not found in DB (check saving logic).")
        else:
            print("\n   FAILURE: Database is empty.")
            
    except Exception as e:
        print(f"   Database Error: {e}")
    finally:
        session.close()
    
    print("--- TEST COMPLETED ---")

if __name__ == "__main__":
    test_lead_node()
