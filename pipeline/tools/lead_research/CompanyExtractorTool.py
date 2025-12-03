"""
Company Extractor Tool - Scrapes URLs and extracts company information from blog/listing content.
Handles scraping internally and uses LLM to parse company data from each URL.
"""

from typing import List, Optional
from pydantic import BaseModel, Field
from langchain.tools.base import BaseTool
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
import logging
import json
import re
import requests
from bs4 import BeautifulSoup

from pipeline.config import get_config

logger = logging.getLogger(__name__)


class CompanyInfo(BaseModel):
    """Structured company information"""
    name: str = Field(..., description="Company name")
    domain: Optional[str] = Field(None, description="Company domain (e.g., 'example.com')")
    website: Optional[str] = Field(None, description="Full website URL")
    description: Optional[str] = Field(None, description="Brief description of the company")
    industry: Optional[str] = Field(None, description="Industry or sector")
    location: Optional[str] = Field(None, description="Company location")


class CompanyExtractorInput(BaseModel):
    """Input for company extraction"""
    urls: List[str] = Field(..., description="List of blog/listing URLs to scrape and extract companies from")
    max_companies: int = Field(10, description="Maximum number of companies to extract per URL")


class CompanyExtractorTool(BaseTool):
    """
    Scrape blog/listing URLs and extract company information.
    Handles scraping internally and uses LLM to identify companies mentioned in the content.
    """
    
    name: str = "company_extractor"
    description: str = (
        "Scrape blog posts or listing pages and extract company information. "
        "Use this to find companies from articles like 'Top 10 SaaS Companies'. "
        "Input should be a JSON string with 'urls' (list) and optional 'max_companies' (int). "
        "Example: {\"urls\": [\"url1\", \"url2\"], \"max_companies\": 10} "
        "Returns: List of companies with names, domains, descriptions, industry, and location."
    )
    # Remove args_schema to bypass Pydantic validation - we'll parse manually
    llm: ChatGoogleGenerativeAI = None
    
    def __init__(self):
        super().__init__()
        config = get_config()
        self.llm = ChatGoogleGenerativeAI(
            model=config.agent.model_name,
            temperature=0,  # Deterministic for extraction
            google_api_key=config.api.google_api_key
        )
        logger.info("CompanyExtractorTool initialized with scraping capability")
    
    def _scrape_url(self, url: str) -> str:
        """Scrape content from a URL"""
        try:
            logger.info(f"Scraping URL: {url}")
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            # Parse HTML
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "footer", "header"]):
                script.decompose()
            
            # Get text
            text = soup.get_text(separator='\n', strip=True)
            
            # Clean up whitespace
            lines = (line.strip() for line in text.splitlines())
            text = '\n'.join(line for line in lines if line)
            
            logger.info(f"Successfully scraped {len(text)} characters from {url}")
            return text
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to scrape {url}: {e}")
            return ""
        except Exception as e:
            logger.error(f"Error scraping {url}: {e}", exc_info=True)
            return ""
    
    def _extract_companies_from_content(self, content: str, max_companies: int) -> List[dict]:
        """Extract companies from scraped content using LLM"""
        
        if not content or len(content) < 100:
            logger.warning("Content too short to extract companies")
            return []
        
        try:
            # Create extraction prompt
            prompt = ChatPromptTemplate.from_messages([
                ("system", """You are a precise data extraction assistant. 
Your task is to extract company information from the provided text.

IMPORTANT RULES:
1. Only extract companies that are explicitly mentioned in the text
2. Extract the company's domain/website if mentioned
3. Do NOT make up or infer information
4. If a company website is mentioned, extract the domain (e.g., from "https://www.example.com" extract "example.com")
5. Ignore the website/blog you're reading FROM - only extract companies mentioned IN the content

Return a JSON array of companies with this structure:
[
  {{
    "name": "Company Name",
    "domain": "example.com",
    "website": "https://www.example.com",
    "description": "Brief description",
    "industry": "Industry if mentioned",
    "location": "Location if mentioned"
  }}
]

If no companies are found, return an empty array: []
"""),
                ("human", "Extract all companies mentioned in this content:\n\n{content}\n\nReturn only the JSON array, nothing else.")
            ])
            
            # Invoke LLM
            chain = prompt | self.llm
            response = chain.invoke({
                "content": content[:8000]  # Limit content length
            })
            
            # Parse response
            response_text = response.content.strip()
            
            # Extract JSON from response (handle markdown code blocks)
            json_match = re.search(r'```(?:json)?\s*(\[.*?\])\s*```', response_text, re.DOTALL)
            if json_match:
                json_text = json_match.group(1)
            else:
                # Try to find JSON array directly
                json_match = re.search(r'\[.*\]', response_text, re.DOTALL)
                if json_match:
                    json_text = json_match.group(0)
                else:
                    json_text = response_text
            
            # Parse JSON
            companies = json.loads(json_text)
            
            # Validate and clean
            validated_companies = []
            for company in companies[:max_companies]:
                try:
                    # Clean domain
                    if company.get("website") and not company.get("domain"):
                        company["domain"] = self._extract_domain(company["website"])
                    
                    # Validate
                    company_info = CompanyInfo(**company)
                    validated_companies.append(company_info.dict())
                    
                except Exception as e:
                    logger.warning(f"Skipping invalid company data: {e}")
                    continue
            
            return validated_companies
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response as JSON: {e}")
            return []
            
        except Exception as e:
            logger.error(f"Error extracting companies from content: {e}", exc_info=True)
            return []
    
    def _run(self, *args, **kwargs) -> str:
        """Scrape URLs and extract companies"""
        
        # Parse input - handle both direct args and JSON string
        urls = []
        max_companies = 10
        
        # Check for positional arguments (LangChain might pass the input string as a positional arg)
        if args:
            first_arg = args[0]
            if isinstance(first_arg, str):
                try:
                    # Try to parse as JSON
                    parsed = json.loads(first_arg)
                    if isinstance(parsed, dict):
                        urls = parsed.get("urls", [])
                        max_companies = parsed.get("max_companies", 10)
                    elif isinstance(parsed, list):
                        urls = parsed
                    else:
                         # Not JSON dict/list, treat as single URL
                        urls = [first_arg]
                except json.JSONDecodeError:
                    # Not JSON, treat as single URL
                    urls = [first_arg]
            elif isinstance(first_arg, list):
                urls = first_arg
                # Check kwargs for max_companies if urls came as positional arg
                max_companies = kwargs.get("max_companies", 10)

        # Check kwargs if no urls found yet
        if not urls:
            # Check if we got a JSON string as first positional arg in kwargs (sometimes happens)
            if len(kwargs) > 0:
                first_key = list(kwargs.keys())[0]
                first_value = kwargs[first_key]
                
                if isinstance(first_value, str):
                    try:
                        # Try to parse as JSON
                        parsed = json.loads(first_value)
                        if isinstance(parsed, dict):
                            urls = parsed.get("urls", [])
                            max_companies = parsed.get("max_companies", 10)
                        elif isinstance(parsed, list):
                            urls = parsed
                    except json.JSONDecodeError:
                        # Not JSON, treat as single URL
                        urls = [first_value]
                elif isinstance(first_value, list):
                    urls = first_value
                    max_companies = kwargs.get("max_companies", 10)
                else:
                    # Check if we have 'urls' key directly
                    urls = kwargs.get("urls", [])
                    max_companies = kwargs.get("max_companies", 10)
        
        if not urls:
            return json.dumps({"error": "No URLs provided", "companies": [], "count": 0})
        
        logger.info(f"Processing {len(urls)} URLs for company extraction")
        
        all_companies = []
        scraped_count = 0
        failed_count = 0
        
        for url in urls:
            # Scrape the URL
            content = self._scrape_url(url)
            
            if not content:
                failed_count += 1
                continue
            
            scraped_count += 1
            
            # Extract companies from content
            companies = self._extract_companies_from_content(content, max_companies)
            
            if companies:
                logger.info(f"Extracted {len(companies)} companies from {url}")
                all_companies.extend(companies)
            else:
                logger.warning(f"No companies found in {url}")
        
        # Remove duplicates based on domain
        unique_companies = []
        seen_domains = set()
        
        for company in all_companies:
            domain = company.get("domain", "")
            if domain and domain not in seen_domains:
                seen_domains.add(domain)
                unique_companies.append(company)
        
        logger.info(f"Total: {len(unique_companies)} unique companies from {scraped_count} URLs ({failed_count} failed)")
        
        return json.dumps({
            "companies": unique_companies,
            "count": len(unique_companies),
            "urls_scraped": scraped_count,
            "urls_failed": failed_count
        }, indent=2)
    
    def _extract_domain(self, url: str) -> str:
        """Extract domain from URL"""
        try:
            # Remove protocol
            domain = re.sub(r'https?://', '', url)
            # Remove www.
            domain = re.sub(r'^www\.', '', domain)
            # Remove path
            domain = domain.split('/')[0]
            # Remove port
            domain = domain.split(':')[0]
            return domain
        except:
            return url
    
    async def _arun(self, *args, **kwargs) -> str:
        """Execute the extraction asynchronously."""
        import asyncio
        return await asyncio.to_thread(self._run, *args, **kwargs)
