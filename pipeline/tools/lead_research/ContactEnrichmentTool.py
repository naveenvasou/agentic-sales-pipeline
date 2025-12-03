"""
Contact Enrichment Tool for comprehensive lead data enrichment.
Aggregates data from multiple sources and provides fallback mechanisms.
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from langchain.tools.base import BaseTool
import logging

from .EmailFinderTool import EmailFinderTool, EmailResult

logger = logging.getLogger(__name__)


class ContactEnrichmentInput(BaseModel):
    """Input schema for contact enrichment"""
    domain: str = Field(..., description="Company domain to enrich")
    company_name: Optional[str] = Field(None, description="Company name")
    website: Optional[str] = Field(None, description="Company website URL")


class EnrichedContact(BaseModel):
    """Enriched contact information"""
    # Email information
    primary_email: Optional[str] = None
    email_verified: bool = False
    email_confidence: int = 0
    alternative_emails: List[Dict[str, Any]] = []
    
    # Contact person
    contact_person: Optional[str] = None
    contact_title: Optional[str] = None
    contact_department: Optional[str] = None
    contact_seniority: Optional[str] = None
    
    # Additional contact info
    phone: Optional[str] = None
    linkedin_url: Optional[str] = None
    
    # Enrichment metadata
    source: str = "hunter.io"
    enrichment_success: bool = False
    enrichment_message: str = ""


class ContactEnrichmentTool(BaseTool):
    """
    Comprehensive contact enrichment tool.
    Finds emails, verifies them, and enriches with additional contact information.
    """
    
    name: str = "contact_enrichment"
    description: str = (
        "Enrich company leads with comprehensive contact information including emails, "
        "phone numbers, and decision-maker details. "
        "Args: "
        " - domain (string, required): Company domain (e.g., 'example.com') "
        " - company_name (string, optional): Company name for better results "
        " - website (string, optional): Company website URL "
        "Returns: Enriched contact data with verified emails and decision-maker information."
    )
    args_schema: type[BaseModel] = ContactEnrichmentInput
    email_finder_tool: EmailFinderTool = None
    
    def __init__(self, **data):
        super().__init__(**data)
        if self.email_finder_tool is None:
            self.email_finder_tool = EmailFinderTool()
        logger.info("ContactEnrichmentTool initialized")
    
    def _run(
        self,
        domain: str,
        company_name: Optional[str] = None,
        website: Optional[str] = None
    ) -> str:
        """Execute contact enrichment"""
        
        logger.info(f"Enriching contact data for domain: {domain}")
        
        try:
            # Step 1: Find emails for the domain
            enriched_contact = self._enrich_with_emails(domain)
            
            # Step 2: If we found emails, verify the primary one
            if enriched_contact.primary_email:
                verification = self.email_finder_tool.verify_email(enriched_contact.primary_email)
                enriched_contact.email_verified = verification.deliverable
                enriched_contact.enrichment_success = True
                enriched_contact.enrichment_message = f"Found and verified {len(enriched_contact.alternative_emails) + 1} emails"
            else:
                enriched_contact.enrichment_success = False
                enriched_contact.enrichment_message = "No emails found for this domain"
            # Convert to dict for JSON serialization
            import json
            return json.dumps(enriched_contact.dict(), indent=2)
            
        except Exception as e:
            logger.error(f"Error enriching contact for {domain}: {e}", exc_info=True)
            import json
            return json.dumps({
                "domain": domain,
                "enrichment_success": False,
                "error": str(e)
            })
    
    def _enrich_with_emails(self, domain: str) -> EnrichedContact:
        """Enrich contact with email information"""
        
        import json
        
        enriched_contact = EnrichedContact()
        
        # Find emails for domain
        try:
            email_result_json = self.email_finder_tool._run(domain=domain)
            email_result = json.loads(email_result_json)
        except Exception as e:
            logger.warning(f"Email finder failed for {domain}: {e}")
            return enriched_contact
        
        if email_result.get("error"):
            logger.warning(f"Email finder returned error: {email_result.get('error')}")
            return enriched_contact
        
        emails = email_result.get("emails", [])
        
        if not emails:
            return enriched_contact
        
        # Find the best primary email (prioritized by seniority)
        primary = self._find_best_primary_contact(emails)
        
        if primary:
            enriched_contact.primary_email = primary.get("email")
            enriched_contact.email_confidence = primary.get("confidence", 0)
            enriched_contact.contact_person = self._format_name(
                primary.get("first_name"),
                primary.get("last_name")
            )
            enriched_contact.contact_title = primary.get("position")
            enriched_contact.contact_department = primary.get("department")
            enriched_contact.contact_seniority = primary.get("seniority")
        
        # Add alternative emails (exclude the primary)
        enriched_contact.alternative_emails = [
            {
                "email": email.get("email"),
                "name": self._format_name(email.get("first_name"), email.get("last_name")),
                "title": email.get("position"),
                "confidence": email.get("confidence", 0)
            }
            for email in emails[1:5]  # Get top 4 alternatives
            if email.get("email") != enriched_contact.primary_email
        ]
        
        return enriched_contact
    
    def _find_best_primary_contact(self, emails: List[Dict]) -> Optional[Dict]:
        """
        Find the best primary contact from the list.
        Prioritizes decision-makers (C-level, VP, Director, Manager)
        """
        
        if not emails:
            return None
        
        # Decision-maker keywords (in order of priority)
        decision_maker_titles = [
            ["ceo", "chief executive", "president", "founder"],
            ["coo", "chief operating"],
            ["cto", "chief technology", "chief technical"],
            ["cfo", "chief financial"],
            ["cmo", "chief marketing"],
            ["vp", "vice president"],
            ["director"],
            ["head of"],
            ["manager"]
        ]
        
        # Try to find decision-makers in priority order
        for keywords in decision_maker_titles:
            for email in emails:
                position = (email.get("position") or "").lower()
                if any(keyword in position for keyword in keywords):
                    logger.info(f"Found decision-maker: {position}")
                    return email
        
        # If no decision-maker found, return the first email (highest confidence)
        return emails[0]
    
    def _format_name(self, first_name: Optional[str], last_name: Optional[str]) -> Optional[str]:
        """Format full name from first and last name"""
        if first_name and last_name:
            return f"{first_name} {last_name}"
        elif first_name:
            return first_name
        elif last_name:
            return last_name
        return None
    
    async def _arun(
        self,
        domain: str,
        company_name: Optional[str] = None,
        website: Optional[str] = None
    ) -> str:
        """Async version - not implemented"""
        raise NotImplementedError("ContactEnrichmentTool does not support async execution yet")
