"""
Deep Scraper Tool - Intelligently scrapes company websites for blogs, press releases, and case studies.
Uses BeautifulSoup for HTML parsing and focuses on recent content.
"""

from typing import Optional, List, Type
from pydantic import BaseModel, Field
from langchain.tools.base import BaseTool
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import json
import logging
from datetime import datetime, timedelta
import re

logger = logging.getLogger(__name__)


class DeepScraperInput(BaseModel):
    """Input schema for deep scraper"""
    domain: str = Field(..., description="The company domain to scrape (e.g., 'razorpay.com')")
    scrape_blog: bool = Field(True, description="Whether to scrape blog posts")
    scrape_press: bool = Field(True, description="Whether to scrape press releases/news")
    scrape_case_studies: bool = Field(False, description="Whether to scrape case studies")
    months_back: int = Field(6, description="Number of months to look back for content")


class DeepScraperTool(BaseTool):
    """Tool for deep scraping of company website content"""
    
    name: str = "deep_scraper"
    description: str = (
        "Intelligently scrape company website content including blog posts, press releases, and case studies. "
        "Automatically discovers and crawls relevant sections of the website. "
        "Args: "
        " - domain (string): The company domain to scrape (e.g., 'company.com'). "
        " - scrape_blog (boolean, optional, default=True): Whether to scrape blog posts. "
        " - scrape_press (boolean, optional, default=True): Whether to scrape press releases/news. "
        " - scrape_case_studies (boolean, optional, default=False): Whether to scrape case studies. "
        " - months_back (integer, optional, default=6): Number of months to look back for content. "
        "Returns: JSON list of scraped content with title, URL, date, content preview. "
        "Example: {\"domain\": \"razorpay.com\", \"scrape_blog\": true, \"scrape_press\": true, \"months_back\": 6}"
    )
    args_schema: Type[BaseModel] = DeepScraperInput
    
    # Class fields for headers and timeout
    headers: dict = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    timeout: int = 10
    
    def __init__(self):
        super().__init__()
        logger.info("DeepScraperTool initialized.")
    
    def _normalize_domain(self, domain: str) -> str:
        """Normalize domain to ensure it has https:// prefix"""
        if not domain.startswith('http'):
            return f'https://{domain}'
        return domain
    
    def _find_content_urls(self, base_url: str, scrape_blog: bool, scrape_press: bool, scrape_case_studies: bool) -> dict:
        """Discover URLs for different content types"""
        urls = {
            'blog': [],
            'press': [],
            'case_studies': []
        }
        
        # Common URL patterns for different content types
        blog_patterns = ['/blog', '/blogs', '/articles', '/resources', '/insights', '/news-and-updates']
        press_patterns = ['/press', '/newsroom', '/media', '/press-release', '/press-releases', '/announcements']
        case_study_patterns = ['/case-studies', '/case-study', '/success-stories', '/customers', '/stories']
        
        try:
            # Scrape main page to find links
            response = requests.get(base_url, headers=self.headers, timeout=self.timeout)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find all links
            all_links = soup.find_all('a', href=True)
            
            for link in all_links:
                href = link['href']
                full_url = urljoin(base_url, href)
                
                # Check if link matches patterns
                if scrape_blog:
                    if any(pattern in href.lower() for pattern in blog_patterns):
                        if full_url not in urls['blog']:
                            urls['blog'].append(full_url)
                
                if scrape_press:
                    if any(pattern in href.lower() for pattern in press_patterns):
                        if full_url not in urls['press']:
                            urls['press'].append(full_url)
                
                if scrape_case_studies:
                    if any(pattern in href.lower() for pattern in case_study_patterns):
                        if full_url not in urls['case_studies']:
                            urls['case_studies'].append(full_url)
            
            # If no URLs found, try direct patterns
            if scrape_blog and not urls['blog']:
                for pattern in blog_patterns[:3]:  # Try top 3 patterns
                    test_url = urljoin(base_url, pattern)
                    try:
                        test_response = requests.head(test_url, headers=self.headers, timeout=5, allow_redirects=True)
                        if test_response.status_code == 200:
                            urls['blog'].append(test_url)
                            break
                    except:
                        continue
            
            if scrape_press and not urls['press']:
                for pattern in press_patterns[:3]:
                    test_url = urljoin(base_url, pattern)
                    try:
                        test_response = requests.head(test_url, headers=self.headers, timeout=5, allow_redirects=True)
                        if test_response.status_code == 200:
                            urls['press'].append(test_url)
                            break
                    except:
                        continue
            
        except Exception as e:
            logger.error(f"Error finding content URLs for {base_url}: {e}")
        
        return urls
    
    def _scrape_content_list(self, url: str, content_type: str, months_back: int) -> List[dict]:
        """Scrape a list of content items from a URL"""
        content_items = []
        
        # Keywords to exclude (generic educational content)
        exclude_keywords = [
            'what is', 'how to', 'guide to', 'tips to', 'best practices',
            'introduction to', 'understanding', 'beginner', 'tutorial',
            'top 10', 'best way to', 'step by step', 'complete guide'
        ]
        
        # Keywords to prioritize (company-specific news)
        priority_keywords = [
            'launch', 'announced', 'introduces', 'unveils', 'releases',
            'partnership', 'collaboration', 'funding', 'raised', 'acquired',
            'milestone', 'achievement', 'award', 'expands', 'grows',
            'appoints', 'hires', 'joins', 'new product', 'feature'
        ]
        
        try:
            response = requests.get(url, headers=self.headers, timeout=self.timeout)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find article/post containers (common patterns)
            # Look for <article> tags first
            articles = soup.find_all('article')
            
            # If no <article> tags, look for common class names
            if not articles:
                articles = soup.find_all(['div', 'section'], class_=re.compile(r'(post|article|blog|entry|item|card)', re.I))
            
            # Limit to reasonable number
            articles = articles[:20]
            
            cutoff_date = datetime.now() - timedelta(days=months_back * 30)
            
            for article in articles:
                try:
                    # Extract title
                    title_elem = article.find(['h1', 'h2', 'h3', 'h4'])
                    title = title_elem.get_text(strip=True) if title_elem else "No title"
                    
                    # Skip generic educational content
                    title_lower = title.lower()
                    if any(keyword in title_lower for keyword in exclude_keywords):
                        logger.debug(f"Skipping generic content: {title}")
                        continue
                    
                    # Extract link
                    link_elem = article.find('a', href=True)
                    link = urljoin(url, link_elem['href']) if link_elem else url
                    
                    # Extract date (common patterns)
                    date_elem = article.find(['time', 'span', 'div'], class_=re.compile(r'(date|time|published)', re.I))
                    date_str = date_elem.get_text(strip=True) if date_elem else ""
                    
                    # Extract snippet/preview
                    snippet_elem = article.find(['p', 'div'], class_=re.compile(r'(excerpt|summary|description|preview)', re.I))
                    if not snippet_elem:
                        snippet_elem = article.find('p')
                    snippet = snippet_elem.get_text(strip=True)[:300] if snippet_elem else ""
                    
                    # Calculate relevance score based on priority keywords
                    relevance_score = 0.5  # Base score
                    text_to_score = (title + " " + snippet).lower()
                    for keyword in priority_keywords:
                        if keyword in text_to_score:
                            relevance_score += 0.1
                    
                    # Only include items with some relevance
                    if relevance_score < 0.6 and content_type == 'blog':
                        logger.debug(f"Skipping low-relevance content: {title} (score: {relevance_score})")
                        continue
                    
                    content_item = {
                        "title": title,
                        "link": link,
                        "date": date_str,
                        "snippet": snippet,
                        "content_type": content_type,
                        "relevance_score": round(relevance_score, 2)
                    }
                    
                    content_items.append(content_item)
                    
                except Exception as item_err:
                    logger.warning(f"Error extracting content item: {item_err}")
                    continue
            
            # Sort by relevance score
            content_items.sort(key=lambda x: x.get('relevance_score', 0), reverse=True)
            
        except Exception as e:
            logger.error(f"Error scraping content list from {url}: {e}")
        
        return content_items
    
    def _run(self, domain: str, scrape_blog: bool = True, scrape_press: bool = True, 
             scrape_case_studies: bool = False, months_back: int = 6) -> str:
        """Execute deep scraping and return results"""
        
        # Handle JSON string input (common with ReAct agents)
        if isinstance(domain, str) and domain.strip().startswith('{'):
            try:
                data = json.loads(domain)
                if isinstance(data, dict):
                    domain = data.get('domain', domain)
                    scrape_blog = data.get('scrape_blog', scrape_blog)
                    scrape_press = data.get('scrape_press', scrape_press)
                    scrape_case_studies = data.get('scrape_case_studies', scrape_case_studies)
                    months_back = data.get('months_back', months_back)
            except Exception as e:
                logger.warning(f"Failed to parse input as JSON: {e}")
        
        logger.info(f"Deep scraping domain: '{domain}' (blog={scrape_blog}, press={scrape_press}, case_studies={scrape_case_studies}, months_back={months_back})")
        
        try:
            base_url = self._normalize_domain(domain)
            all_content = []
            
            # Step 1: Find content URLs
            logger.info(f"Discovering content URLs for {base_url}")
            content_urls = self._find_content_urls(base_url, scrape_blog, scrape_press, scrape_case_studies)
            
            # Step 2: Scrape blog content
            if scrape_blog and content_urls['blog']:
                logger.info(f"Scraping blog content from {len(content_urls['blog'])} URLs")
                for blog_url in content_urls['blog'][:2]:  # Limit to 2 blog URLs
                    blog_items = self._scrape_content_list(blog_url, "blog", months_back)
                    all_content.extend(blog_items)
            
            # Step 3: Scrape press releases
            if scrape_press and content_urls['press']:
                logger.info(f"Scraping press releases from {len(content_urls['press'])} URLs")
                for press_url in content_urls['press'][:2]:  # Limit to 2 press URLs
                    press_items = self._scrape_content_list(press_url, "press", months_back)
                    all_content.extend(press_items)
            
            # Step 4: Scrape case studies
            if scrape_case_studies and content_urls['case_studies']:
                logger.info(f"Scraping case studies from {len(content_urls['case_studies'])} URLs")
                for case_url in content_urls['case_studies'][:1]:  # Limit to 1 case study URL
                    case_items = self._scrape_content_list(case_url, "case_study", months_back)
                    all_content.extend(case_items)
            
            # Deduplicate by link
            seen_links = set()
            unique_content = []
            for item in all_content:
                if item['link'] not in seen_links:
                    seen_links.add(item['link'])
                    unique_content.append(item)
            
            logger.info(f"Successfully scraped {len(unique_content)} unique content items from '{domain}'")
            
            if not unique_content:
                logger.warning(f"No content found for domain '{domain}'")
                return json.dumps({
                    "domain": domain,
                    "content_count": 0,
                    "content": [],
                    "message": f"No content found for {domain}. The website may not have a blog or press section, or they may be blocking scrapers."
                })
            
            return json.dumps({
                "domain": domain,
                "content_count": len(unique_content),
                "content": unique_content,
                "discovered_urls": {
                    "blog": content_urls['blog'][:2],
                    "press": content_urls['press'][:2],
                    "case_studies": content_urls['case_studies'][:1]
                }
            }, indent=2)
            
        except Exception as e:
            logger.error(f"Error in deep scraper for '{domain}': {e}", exc_info=True)
            return json.dumps({
                "error": f"Deep scraping failed: {str(e)}",
                "domain": domain
            })
    
    async def _arun(self, domain: str, scrape_blog: bool = True, scrape_press: bool = True, 
                    scrape_case_studies: bool = False, months_back: int = 6) -> str:
        """Execute the scraper asynchronously"""
        import asyncio
        return await asyncio.to_thread(self._run, domain, scrape_blog, scrape_press, scrape_case_studies, months_back)
