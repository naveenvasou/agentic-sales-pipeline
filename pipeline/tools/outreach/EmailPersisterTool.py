"""
Email Persister Tool - Saves generated outreach emails to the database.
"""

from typing import List, Optional, Dict, Any
from langchain.tools.base import BaseTool
import logging
import json
from datetime import datetime

from pipeline.database import get_db_session, OutreachEmail, Lead

logger = logging.getLogger(__name__)

class EmailPersisterTool(BaseTool):
    """Tool for saving generated outreach emails to the database"""
    
    name: str = "email_persister"
    description: str = (
        "Saves a generated outreach email draft to the database. "
        "Input: JSON string with 'lead_email', 'subject', 'body', 'personalization_elements', 'call_to_action', and optional 'lead_id'. "
        "Returns: JSON with 'status' and 'email_id'."
    )
    
    def _run(self, *args, **kwargs) -> str:
        """Save email to database"""
        
        # Parse input - flexible to handle agent's various input formats
        lead_id = None
        lead_email = None
        subject = None
        body = None
        personalization_elements = []
        call_to_action = None
        
        # Try to parse from args (single JSON string)
        if args and len(args) > 0:
            first_arg = args[0]
            if isinstance(first_arg, str) and first_arg.strip().startswith('{'):
                try:
                    data = json.loads(first_arg)
                    lead_id = data.get('lead_id')
                    lead_email = data.get('lead_email')
                    subject = data.get('subject')
                    body = data.get('body')
                    personalization_elements = data.get('personalization_elements', [])
                    call_to_action = data.get('call_to_action')
                except Exception as e:
                    logger.error(f"Failed to parse JSON from args: {e}")
        
        # Try kwargs to override or fill missing fields
        if 'lead_id' in kwargs:
            lead_id = kwargs['lead_id']
        if 'lead_email' in kwargs:
            lead_email = kwargs['lead_email']
        if 'subject' in kwargs:
            subject = kwargs['subject']
        if 'body' in kwargs:
            body = kwargs['body']
        if 'personalization_elements' in kwargs:
            personalization_elements = kwargs['personalization_elements']
        if 'call_to_action' in kwargs:
            call_to_action = kwargs['call_to_action']
        
        logger.info(f"Email persister received: lead_email={lead_email}, subject={subject}")
        
        # Validate required fields
        if (not lead_email and not lead_id) or not subject or not body:
            return json.dumps({
                "status": "error",
                "message": f"Missing required fields. Must provide either lead_email or lead_id. Received: lead_email={lead_email}, lead_id={lead_id}, subject={subject}"
            })
        
        session = get_db_session()
        try:
            lead = None
            # Find lead if ID provided
            if lead_id:
                lead = session.query(Lead).filter(Lead.id == lead_id).first()
                if not lead:
                    return json.dumps({
                        "status": "error",
                        "message": f"Lead with ID {lead_id} not found in database."
                    })
            # Find lead by email if ID not provided
            elif lead_email:
                lead = session.query(Lead).filter(Lead.email == lead_email).first()
                if not lead:
                    return json.dumps({
                        "status": "error",
                        "message": f"Lead with email {lead_email} not found in database."
                    })
                    
            if lead:
                lead_id = lead.id
                # If lead_email was missing, try to get it from the lead record
                if not lead_email:
                    lead_email = lead.email
            
            # Create outreach email record
            email = OutreachEmail(
                lead_id=lead_id,
                subject=subject,
                email_body=body,
                personalization_elements=personalization_elements if isinstance(personalization_elements, list) else [],
                call_to_action=call_to_action or "Reply to this email",
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
                # Default estimates
                estimated_open_rate=0.0,
                estimated_response_rate=0.0
            )
            
            session.add(email)
            session.commit()
            
            logger.info(f"Saved outreach email for lead {lead_id} (ID: {email.id})")
            
            return json.dumps({
                "status": "success",
                "email_id": email.id,
                "message": "Email draft saved successfully"
            })
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error saving outreach email: {e}")
            return json.dumps({
                "status": "error",
                "message": f"Database error: {str(e)}"
            })
        finally:
            session.close()
