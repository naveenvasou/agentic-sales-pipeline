"""
Test script for Outreach Agent
"""

import sys
import os
import json

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.agents.outreach_agent import create_outreach_agent
from pipeline.database import get_db_session, Lead

def test_outreach_agent():
    print("\n" + "="*60)
    print("TESTING Outreach Agent")
    print("="*60)
    
    # Mock Data
    research_data = {
        "company_name": "Razorpay",
        "key_insights": [
            {"type": "funding", "title": "Razorpay raises $160M Series E", "date": "2024-11-15"}
        ],
        "company_signals": {
            "recent_funding": "Series E - $160M",
            "growth_indicators": ["Hiring aggressively", "Expanding to SE Asia"]
        },
        "personalization_hooks": [
            "Congrats on the Series E funding!",
            "Saw you are expanding to SE Asia - complex compliance needs?"
        ]
    }
    
    product_description = (
        "We provide an AI-powered compliance automation platform that helps fintechs "
        "enter new markets 3x faster by handling local regulations automatically."
    )
    
    lead_info = {
        "name": "Khilan Haria",
        "email": "khilan.haria@razorpay.com", # Mock email
        "title": "SVP Product"
    }
    
    # Ensure mock lead exists in DB for foreign key constraint
    session = get_db_session()
    try:
        lead = session.query(Lead).filter(Lead.email == lead_info["email"]).first()
        if not lead:
            lead = Lead(
                lead_id=f"mock_{lead_info['email']}", # Unique ID
                email=lead_info["email"],
                contact_person=lead_info["name"],
                name=research_data["company_name"],
                contact_title=lead_info["title"],
                pipeline_id="mock_pipeline"
            )
            session.add(lead)
            session.commit()
            print(f"Created mock lead: {lead.email} (ID: {lead.id})")
        else:
            print(f"Using existing mock lead: {lead.email} (ID: {lead.id})")
            
        lead_id = lead.id
    except Exception as e:
        print(f"Database setup failed: {e}")
        return
    finally:
        session.close()

    # Run Agent
    try:
        agent = create_outreach_agent()
        
        input_payload = {
            "input": f"Write an outreach email to {lead_info['name']} at {research_data['company_name']}.",
            "research_data": json.dumps(research_data),
            "product_description": product_description,
            "lead_info": json.dumps(lead_info)
        }
        
        print("\nRunning agent...")
        result = agent.invoke(input_payload)
        
        print("\n✓ Agent execution completed")
        print(f"Output: {result.get('output')}")
        
    except Exception as e:
        print(f"\n✗ Agent execution failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_outreach_agent()
