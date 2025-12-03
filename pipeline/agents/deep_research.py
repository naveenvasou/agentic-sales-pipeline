"""
Deep Research Agent - Performs comprehensive company research using news search and web scraping.
Finds recent updates, funding, product launches, and other insights for personalized outreach.
"""

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import create_react_agent, AgentExecutor
from langchain_core.prompts import PromptTemplate
from pipeline.tools import NewsSearchTool, DeepScraperTool, WebIngestTool, VectorQueryTool
import logging
import json
from datetime import datetime

from pipeline.config import get_config
from pipeline.database import get_db_session, CompanyResearch

logging.basicConfig(
    filename='deep_research_agent_run.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_deep_research_agent():
    """
    Creates and returns a LangChain ReAct agent for deep company research.
    """
    logger.info("Starting the Deep Research Agent creation process.")
    
    # Load configuration
    config = get_config()
    logger.info(f"Using model: {config.agent.model_name}")
    
    # Create simplified ReAct prompt with clear instructions
    template = """You are a Deep Research Agent specialized in finding company insights for outreach emails.

        You have access to the following tools:

        {tools}

        === YOUR TASK ===
        Research the given company by:
        1. Finding recent news using news_search
        2. Finding blog posts and press releases using deep_scraper  
        3. Extracting key insights from the results
        4. Creating personalization hooks for outreach

        === HOW TO USE TOOLS ===

        **news_search** - Finds recent news articles
        Input: {{"company_name": "CompanyName", "domain": "company.com", "days_back": 90, "max_results": 10}}
        Output: JSON with "news" array containing articles with title, link, snippet, date, source

        **deep_scraper** - Scrapes company blog and press releases
        Input: {{"domain": "company.com", "scrape_blog": true, "scrape_press": true, "months_back": 6}}
        Output: JSON with "content" array containing items with title, link, snippet, date, content_type

        === HOW TO CREATE OUTPUT ===

        1. Run news_search first
        2. Look at the "news" array in the output
        3. For each news article, create a key_insight entry
        4. Run deep_scraper next
        5. Look at the "content" array in the output
        6. For each relevant blog/press item, create a key_insight entry
        7. Create personalization_hooks based on the insights

        Example:
        If news_search returns: {{"news": [{{"title": "Razorpay launches Turbo UPI", "date": "8 Apr 2025"}}]}}
        Then create: 
        {{"key_insights": [{{"type": "product_launch", "title": "Razorpay launches Turbo UPI", "date": "8 Apr 2025", "details": "Razorpay launched Turbo UPI for faster payments", "source_url": "...", "relevance_score": 0.9}}]}}

        === OUTPUT FORMAT ===
        Return ONLY valid JSON in this format:
        {{
        "company_name": "CompanyName",
        "domain": "company.com",
        "research_date": "2025-12-02",
        "key_insights": [
            {{
            "type": "funding|product_launch|partnership|milestone",
            "title": "News or blog title",
            "date": "Date from article",
            "details": "What happened",
            "source_url": "URL",
            "relevance_score": 0.8
            }}
        ],
        "company_signals": {{
            "recent_funding": "Details or N/A",
            "growth_indicators": ["List of growth signals"],
            "recent_milestones": ["List of achievements"]
        }},
        "personalization_hooks": [
            "Specific talking point for outreach based on insights"
        ],
        "summary": "Brief summary of findings"
        }}

        IMPORTANT: 
        - Parse the tool outputs carefully
        - Extract insights from the "news" and "content" arrays
        - Create personalized hooks based on actual findings
        - If you find 5 news articles, create 5 key_insights entries

        Use the following format:

        Question: the input question you must answer
        Thought: you should always think about what to do
        Action: the action to take, should be one of [{tool_names}]
        Action Input: the input to the action
        Observation: the result of the action
        ... (this Thought/Action/Action Input/Observation can repeat N times)
        Thought: I now know the final answer
        Final Answer: the final answer to the original input question

        Begin!

        Question: {input}
        Thought:{agent_scratchpad}"""

    prompt = PromptTemplate.from_template(template)
    logger.info("ReAct prompt template initialized with 3-step deep research workflow.")
    
    # Initialize LLM
    llm = ChatGoogleGenerativeAI(
        model=config.agent.model_name,
        temperature=config.agent.temperature,
        google_api_key=config.api.google_api_key
    )
    logger.info(f"LLM model configured: {config.agent.model_name}")
    
    # Initialize tools
    try:
        news_search = NewsSearchTool(config.api.serpapi_key)
        deep_scraper = DeepScraperTool()
        
        # Simple 2-tool setup for focused research
        tools = [news_search, deep_scraper]
        logger.info(f"Tools successfully initialized: {[tool.name for tool in tools]}")
        
    except Exception as e:
        logger.error(f"Failed to initialize tools: {e}")
        raise Exception(f"Failed to initialize tools: {e}")
    
    # Create ReAct agent with AgentExecutor
    agent = create_react_agent(llm, tools, prompt)
    agent_executor = AgentExecutor(
        agent=agent, 
        tools=tools, 
        verbose=True,  # Enable verbose for debugging
        handle_parsing_errors=True,
        max_iterations=8,  # Reduced iterations for simpler workflow
        max_execution_time=60  # 1 minute timeout
    )
    logger.info("AgentExecutor created for Deep Research Agent (2-tool simplified workflow).")
    
    return agent_executor


def save_research_to_db(research_data: dict, session=None):
    """
    Save research results to the database.
    
    Args:
        research_data: Dict containing research results
        session: Database session (optional, will create if not provided)
    """
    should_close_session = False
    if session is None:
        session = get_db_session()
        should_close_session = True
    
    try:
        # Check if research already exists for this domain
        existing_research = session.query(CompanyResearch).filter(
            CompanyResearch.domain == research_data.get('domain')
        ).first()
        
        if existing_research:
            # Update existing research
            existing_research.company_name = research_data.get('company_name')
            existing_research.research_date = datetime.utcnow()
            existing_research.key_insights = research_data.get('key_insights')
            existing_research.company_signals = research_data.get('company_signals')
            existing_research.personalization_hooks = research_data.get('personalization_hooks')
            existing_research.raw_news = research_data.get('raw_news')
            existing_research.raw_scraped_content = research_data.get('raw_scraped_content')
            existing_research.updated_at = datetime.utcnow()
            
            logger.info(f"Updated existing research for {research_data.get('domain')}")
        else:
            # Create new research entry
            new_research = CompanyResearch(
                company_name=research_data.get('company_name'),
                domain=research_data.get('domain'),
                research_date=datetime.utcnow(),
                key_insights=research_data.get('key_insights'),
                company_signals=research_data.get('company_signals'),
                personalization_hooks=research_data.get('personalization_hooks'),
                raw_news=research_data.get('raw_news'),
                raw_scraped_content=research_data.get('raw_scraped_content')
            )
            session.add(new_research)
            
            logger.info(f"Created new research entry for {research_data.get('domain')}")
        
        session.commit()
        logger.info(f"Research data saved to database for {research_data.get('domain')}")
        
    except Exception as e:
        session.rollback()
        logger.error(f"Error saving research to database: {e}")
        raise
    finally:
        if should_close_session:
            session.close()


def get_research_from_db(domain: str, max_age_days: int = 30):
    """
    Retrieve research from database if it exists and is fresh enough.
    
    Args:
        domain: Company domain
        max_age_days: Maximum age of research in days (default: 30)
    
    Returns:
        Research data dict or None if not found/too old
    """
    session = get_db_session()
    try:
        research = session.query(CompanyResearch).filter(
            CompanyResearch.domain == domain
        ).first()
        
        if research:
            # Check if research is fresh enough
            age = datetime.utcnow() - research.research_date
            if age.days <= max_age_days:
                logger.info(f"Found fresh research for {domain} ({age.days} days old)")
                return research.to_dict()
            else:
                logger.info(f"Research for {domain} is too old ({age.days} days), needs refresh")
                return None
        else:
            logger.info(f"No research found for {domain}")
            return None
    
    except Exception as e:
        logger.error(f"Error retrieving research from database: {e}")
        return None
    finally:
        session.close()
