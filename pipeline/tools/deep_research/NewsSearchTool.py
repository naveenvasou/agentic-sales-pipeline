"""
News Search Tool - Searches for recent company news and updates using Google News via SerpAPI.
Focuses on funding, product launches, partnerships, and other relevant company updates.
"""

from typing import Optional, List, Type
from pydantic import BaseModel, Field
from langchain.tools.base import BaseTool
import serpapi
import json
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class NewsSearchInput(BaseModel):
    """Input schema for news search"""
    company_name: str = Field(..., description="The company name to search news for")
    domain: Optional[str] = Field(None, description="The company domain (optional, helps with filtering)")
    days_back: int = Field(90, description="Number of days to look back for news (default: 90)")
    max_results: int = Field(10, description="Maximum number of news results to return")


class NewsSearchTool(BaseTool):
    """Tool for searching recent company news via Google News"""
    
    name: str = "news_search"
    description: str = (
        "Search for recent company news and updates using Google News. "
        "Finds news about funding, product launches, partnerships, leadership changes, acquisitions, and awards. "
        "Args: "
        " - company_name (string): The company name to search news for. "
        " - domain (string, optional): The company domain to help filter results. "
        " - days_back (integer, optional, default=90): Number of days to look back for news. "
        " - max_results (integer, optional, default=10): Maximum number of news results to return. "
        "Returns: JSON list of news articles with title, link, snippet, date, source. "
        "Example: {\"company_name\": \"Razorpay\", \"domain\": \"razorpay.com\", \"days_back\": 90, \"max_results\": 10}"
    )
    args_schema: Type[BaseModel] = NewsSearchInput
    api_key: str = ""
    
    def __init__(self, api_key: str):
        super().__init__()
        self.api_key = api_key
        logger.info("NewsSearchTool initialized.")
    
    def _build_search_queries(self, company_name: str, domain: Optional[str] = None) -> List[str]:
        """Build multiple targeted search queries to find relevant news"""
        queries = [
            f'"{company_name}" (funding OR investment OR raised OR "Series A" OR "Series B" OR "Series C")',
            f'"{company_name}" (launch OR launched OR announced OR partnership OR collaboration)',
            f'"{company_name}" (acquisition OR acquired OR merger OR hiring OR "new hire")',
            f'"{company_name}" (product OR feature OR update OR release)',
        ]
        
        # Add domain-specific query if provided
        if domain:
            queries.append(f'site:{domain} (announced OR launch OR news)')
        
        return queries
    
    def _run(self, company_name: str, domain: Optional[str] = None, days_back: int = 90, max_results: int = 10) -> str:
        """Execute news search and return results"""
        
        # Handle JSON string input (common with ReAct agents)
        # Handle JSON string input (common with ReAct agents)
        if isinstance(company_name, str) and company_name.strip().startswith('{'):
            try:
                data = json.loads(company_name)
                if isinstance(data, dict):
                    company_name = data.get('company_name', company_name)
                    domain = data.get('domain', domain)
                    days_back = data.get('days_back', days_back)
                    max_results = data.get('max_results', max_results)
            except Exception as e:
                logger.warning(f"Failed to parse input as JSON: {e}")
        
        logger.info(f"Searching news for company: '{company_name}' (last {days_back} days, max {max_results} results)")
        
        try:
            all_news = []
            seen_urls = set()
            
            # Calculate date range
            date_from = (datetime.now() - timedelta(days=days_back)).strftime('%Y-%m-%d')
            
            # Run multiple targeted queries
            search_queries = self._build_search_queries(company_name, domain)
            results_per_query = max(2, max_results // len(search_queries))  # Distribute results across queries
            
            for query in search_queries:
                try:
                    params = {
                        "engine": "google",
                        "q": query,
                        "google_domain": "google.com",
                        "hl": "en",
                        "gl": "in",
                        "api_key": self.api_key,
                        "tbm": "nws",  # News search
                        "tbs": f"cdr:1,cd_min:{date_from}",  # Date range
                        "num": results_per_query
                    }
                    
                    logger.debug(f"Executing news search query: {query}")
                    results = serpapi.search(params)
                    
                    if "news_results" in results:
                        for item in results["news_results"][:results_per_query]:
                            url = item.get("link", "")
                            
                            # Deduplicate by URL
                            if url and url not in seen_urls:
                                seen_urls.add(url)
                                news_item = {
                                    "title": item.get("title", ""),
                                    "link": url,
                                    "snippet": item.get("snippet", ""),
                                    "date": item.get("date", ""),
                                    "source": item.get("source", ""),
                                    "thumbnail": item.get("thumbnail", "")
                                }
                                all_news.append(news_item)
                                
                                # Stop if we've reached max_results
                                if len(all_news) >= max_results:
                                    break
                    
                    # Stop if we've reached max_results
                    if len(all_news) >= max_results:
                        break
                        
                except Exception as query_err:
                    logger.warning(f"Error executing query '{query}': {query_err}")
                    continue
            
            # Sort by date (most recent first) if dates are available
            all_news.sort(key=lambda x: x.get("date", ""), reverse=True)
            
            # Trim to max_results
            all_news = all_news[:max_results]
            
            logger.info(f"Successfully retrieved {len(all_news)} news articles for '{company_name}'")
            
            if not all_news:
                logger.warning(f"No news found for '{company_name}' in the last {days_back} days.")
                return json.dumps({
                    "company_name": company_name,
                    "news_count": 0,
                    "news": [],
                    "message": f"No recent news found for {company_name} in the last {days_back} days"
                })
            
            return json.dumps({
                "company_name": company_name,
                "news_count": len(all_news),
                "news": all_news,
                "date_range": f"Last {days_back} days"
            }, indent=2)
            
        except Exception as e:
            logger.error(f"Error in news search for '{company_name}': {e}", exc_info=True)
            return json.dumps({
                "error": f"News search failed: {str(e)}",
                "company_name": company_name
            })
    
    async def _arun(self, company_name: str, domain: Optional[str] = None, days_back: int = 90, max_results: int = 10) -> str:
        """Execute the search asynchronously"""
        import asyncio
        return await asyncio.to_thread(self._run, company_name, domain, days_back, max_results)
