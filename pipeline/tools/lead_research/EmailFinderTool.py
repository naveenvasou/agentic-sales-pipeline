"""
Email Finder Tool using Hunter.io API for finding and verifying business email addresses.
"""

from typing import Optional, List, Type, Dict, Any
from pydantic import BaseModel, Field
from langchain.tools.base import BaseTool
import requests
import json
import logging
from datetime import datetime

from pipeline.config import get_config

logger = logging.getLogger(__name__)


class EmailFinderInput(BaseModel):
    """Input schema for email finder"""
    domain: Optional[str] = Field(None, description="Company domain to search for emails")
    first_name: Optional[str] = Field(None, description="First name of the person")
    last_name: Optional[str] = Field(None, description="Last name of the person")
    company: Optional[str] = Field(None, description="Company name")


class EmailResult(BaseModel):
    """Email result model"""
    email: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    position: Optional[str] = None
    department: Optional[str] = None
    seniority: Optional[str] = None
    confidence: int = 0
    type: str = "personal"  # personal or generic
    source: str = "hunter.io"


class VerificationResult(BaseModel):
    """Email verification result"""
    email: str
    deliverable: bool
    score: int
    status: str  # valid, invalid, accept_all, unknown, etc.
    smtp_check: bool = False
    source: str = "hunter.io"


class EmailFinderTool(BaseTool):
    """Tool for finding and verifying email addresses using Hunter.io API"""
    
    name: str = "email_finder"
    description: str = (
        "Find and verify business email addresses using Hunter.io API. "
        "Can search for emails by domain, find specific person's email, or verify existing emails. "
        "Args: "
        " - domain (string, optional): Company domain (e.g., 'example.com') "
        " - first_name (string, optional): Person's first name "
        " - last_name (string, optional): Person's last name "
        " - company (string, optional): Company name "
        "Returns: JSON with found emails, verification status, and confidence scores. "
        "Example: {\"domain\": \"google.com\"} returns all emails found for Google. "
        "Example: {\"first_name\": \"John\", \"last_name\": \"Doe\", \"domain\": \"example.com\"} finds John Doe's email."
    )
    # Remove args_schema to bypass Pydantic validation
    api_key: str = ""
    base_url: str = "https://api.hunter.io/v2"
    last_request_time: float = 0
    rate_limit_delay: float = 1.0  # Seconds between requests
    
    def __init__(self):
        super().__init__()
        config = get_config()
        self.api_key = config.api.hunter_api_key or ""
        
        if not self.api_key:
            logger.warning(
                "Hunter.io API key not found. Email finding will be disabled. "
                "Add HUNTER_API_KEY to .env file to enable this feature."
            )
        else:
            logger.info("EmailFinderTool initialized with Hunter.io API")
            
    def _wait_for_rate_limit(self):
        """Ensure we don't hit rate limits"""
        import time
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        if time_since_last < self.rate_limit_delay:
            time.sleep(self.rate_limit_delay - time_since_last)
        self.last_request_time = time.time()

    def _make_request(self, url: str, params: dict) -> dict:
        """Make API request with retry logic"""
        import time
        max_retries = 3
        backoff = 2
        
        for attempt in range(max_retries):
            try:
                self._wait_for_rate_limit()
                response = requests.get(url, params=params, timeout=10)
                
                if response.status_code == 429:
                    wait_time = backoff ** attempt
                    logger.warning(f"Rate limited. Waiting {wait_time}s before retry...")
                    time.sleep(wait_time)
                    continue
                    
                response.raise_for_status()
                return response.json()
                
            except requests.exceptions.RequestException as e:
                if attempt == max_retries - 1:
                    raise e
                logger.warning(f"Request failed: {e}. Retrying...")
                time.sleep(1)
        
        return {}

    def _run(self, *args, **kwargs) -> str:
        """Execute email finding"""
        
        # Parse input - handle both direct args and JSON string
        domain = None
        first_name = None
        last_name = None
        company = None
        
        # Check for positional arguments
        if args:
            first_arg = args[0]
            if isinstance(first_arg, str):
                try:
                    # Try to parse as JSON
                    parsed = json.loads(first_arg)
                    if isinstance(parsed, dict):
                        domain = parsed.get("domain")
                        first_name = parsed.get("first_name")
                        last_name = parsed.get("last_name")
                        company = parsed.get("company")
                    else:
                        # Treat as domain string
                        domain = first_arg
                except json.JSONDecodeError:
                    # Not JSON, treat as domain string
                    domain = first_arg
        
        # Check kwargs (override if present)
        if kwargs:
            # Check if first kwarg is a JSON string (sometimes happens)
            if len(kwargs) > 0 and isinstance(list(kwargs.values())[0], str):
                try:
                    first_val = list(kwargs.values())[0]
                    parsed = json.loads(first_val)
                    if isinstance(parsed, dict):
                        domain = parsed.get("domain") or domain
                        first_name = parsed.get("first_name") or first_name
                        last_name = parsed.get("last_name") or last_name
                        company = parsed.get("company") or company
                except:
                    pass
            
            domain = kwargs.get("domain") or domain
            first_name = kwargs.get("first_name") or first_name
            last_name = kwargs.get("last_name") or last_name
            company = kwargs.get("company") or company
            
        if not self.api_key:
            return json.dumps({
                "error": "Hunter.io API key not configured",
                "message": "Please add HUNTER_API_KEY to your .env file"
            })
        
        try:
            # Clean domain if present
            if domain:
                domain = extract_domain_from_url(domain)
            
            # If first_name and last_name provided, use email finder
            if first_name and last_name and domain:
                logger.info(f"Finding email for {first_name} {last_name} at {domain}")
                result = self._find_email_by_name(first_name, last_name, domain)
                
            # If only domain provided, use domain search
            elif domain:
                logger.info(f"Searching for emails at domain: {domain}")
                result = self._find_emails_by_domain(domain)
                
            else:
                return json.dumps({
                    "error": "Invalid input",
                    "message": "Provide either 'domain' or 'first_name + last_name + domain'"
                })
            
            return json.dumps(result, indent=2)
            
        except Exception as e:
            logger.error(f"Error in EmailFinderTool: {e}", exc_info=True)
            return json.dumps({"error": str(e)})
    
    def _find_emails_by_domain(self, domain: str, limit: int = 10) -> Dict[str, Any]:
        """Find all emails for a domain using Hunter.io domain search"""
        
        url = f"{self.base_url}/domain-search"
        params = {
            "domain": domain,
            "api_key": self.api_key,
            "limit": limit
        }
        
        try:
            data = self._make_request(url, params)
            
            if "data" not in data:
                return {"domain": domain, "emails": [], "count": 0}
            
            domain_data = data["data"]
            emails = []
            
            # Extract emails from response
            for email_data in domain_data.get("emails", []):
                email_result = EmailResult(
                    email=email_data.get("value"),
                    first_name=email_data.get("first_name"),
                    last_name=email_data.get("last_name"),
                    position=email_data.get("position"),
                    department=email_data.get("department"),
                    seniority=email_data.get("seniority"),
                    confidence=email_data.get("confidence", 0),
                    type=email_data.get("type", "personal")
                )
                emails.append(email_result.dict())
            
            # Sort by confidence (highest first) and seniority
            emails = self._prioritize_emails(emails)
            
            result = {
                "domain": domain,
                "emails": emails,
                "count": len(emails),
                "organization": domain_data.get("organization"),
                "pattern": domain_data.get("pattern"),
                "primary_email": emails[0] if emails else None
            }
            
            logger.info(f"Found {len(emails)} emails for {domain}")
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Hunter.io API error for domain {domain}: {e}")
            return {
                "domain": domain,
                "emails": [],
                "count": 0,
                "error": str(e)
            }
    
    def _find_email_by_name(
        self,
        first_name: str,
        last_name: str,
        domain: str
    ) -> Dict[str, Any]:
        """Find a specific person's email using Hunter.io email finder"""
        
        url = f"{self.base_url}/email-finder"
        params = {
            "domain": domain,
            "first_name": first_name,
            "last_name": last_name,
            "api_key": self.api_key
        }
        
        try:
            data = self._make_request(url, params)
            
            if "data" not in data or not data["data"].get("email"):
                return {
                    "found": False,
                    "first_name": first_name,
                    "last_name": last_name,
                    "domain": domain,
                    "message": "No email found"
                }
            
            email_data = data["data"]
            email_result = EmailResult(
                email=email_data.get("email"),
                first_name=email_data.get("first_name"),
                last_name=email_data.get("last_name"),
                position=email_data.get("position"),
                department=email_data.get("department"),
                seniority=email_data.get("seniority"),
                confidence=email_data.get("score", 0)
            )
            
            result = {
                "found": True,
                "email": email_result.dict(),
                "sources": email_data.get("sources", [])
            }
            
            logger.info(f"Found email for {first_name} {last_name}: {email_result.email}")
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Hunter.io API error for {first_name} {last_name} at {domain}: {e}")
            return {
                "found": False,
                "first_name": first_name,
                "last_name": last_name,
                "domain": domain,
                "error": str(e)
            }
    
    def verify_email(self, email: str) -> VerificationResult:
        """Verify an email address using Hunter.io email verifier"""
        
        if not self.api_key:
            return VerificationResult(
                email=email,
                deliverable=False,
                score=0,
                status="error: API key not configured"
            )
        
        url = f"{self.base_url}/email-verifier"
        params = {
            "email": email,
            "api_key": self.api_key
        }
        
        try:
            data = self._make_request(url, params)
            
            if "data" not in data:
                return VerificationResult(
                    email=email,
                    deliverable=False,
                    score=0,
                    status="error"
                )
            
            verify_data = data["data"]
            result = VerificationResult(
                email=email,
                deliverable=verify_data.get("status") == "valid",
                score=verify_data.get("score", 0),
                status=verify_data.get("result", "unknown"),
                smtp_check=verify_data.get("smtp_check", False)
            )
            
            logger.info(f"Verified email {email}: {result.status} (score: {result.score})")
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Hunter.io verification error for {email}: {e}")
            return VerificationResult(
                email=email,
                deliverable=False,
                score=0,
                status=f"error: {str(e)}"
            )
    
    def _prioritize_emails(self, emails: List[Dict]) -> List[Dict]:
        """Prioritize emails by seniority and confidence"""
        
        # Seniority priority order
        seniority_order = {
            "executive": 5,
            "senior": 4,
            "manager": 3,
            "junior": 2,
            "": 1
        }
        
        def sort_key(email):
            # Seniority scoring (handle None values)
            seniority_score = seniority_order.get(
                (email.get("seniority") or "").lower(), 
                1
            )
            
            # Confidence score
            confidence_score = email.get("confidence", 0)
            
            # Combined score (seniority weighted more heavily)
            return (seniority_score * 10) + confidence_score
        
        return sorted(emails, key=sort_key, reverse=True)
    
    async def _arun(self, *args, **kwargs) -> str:
        """Execute the email finding asynchronously."""
        import asyncio
        return await asyncio.to_thread(self._run, *args, **kwargs)


def extract_domain_from_url(url: str) -> Optional[str]:
    """Extract domain from URL"""
    import re
    from urllib.parse import urlparse
    
    try:
        # Handle URLs with or without protocol
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        
        parsed = urlparse(url)
        domain = parsed.netloc or parsed.path
        
        # Remove www. prefix
        domain = re.sub(r'^www\.', '', domain)
        
        # Remove trailing slashes
        domain = domain.rstrip('/')
        
        return domain if domain else None
        
    except Exception as e:
        logger.error(f"Error extracting domain from {url}: {e}")
        return None
