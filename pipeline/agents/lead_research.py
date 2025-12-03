"""
Lead Research Agent - Optimized version with email enrichment integration.
Uses create_react_agent directly without AgentExecutor wrapper.
"""

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import create_react_agent, AgentExecutor
from langchain_core.prompts import PromptTemplate
from pipeline.tools import GoogleSearchTool, EmailFinderTool, CompanyExtractorTool
import logging

from pipeline.config import get_config

logging.basicConfig(
    filename='lead_research_agent_run.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_lead_generation_agent():
    """
    Creates and returns a LangChain ReAct agent for lead generation with email enrichment.
    """
    logger.info("Starting the Lead Generation Agent creation process.")
    
    # Load configuration
    config = get_config()
    logger.info(f"Using model: {config.agent.model_name}")
    
    # Create simplified ReAct prompt - using email_finder directly
    template = """You are a Lead Research Agent specialized in finding and enriching B2B company leads.

You have access to the following tools:

{tools}

=== WORKFLOW - Follow these 3 steps exactly ===

STEP 1: SEARCH FOR BLOG/LISTING PAGES
- Use google_search to find blog posts and listing pages about companies
- Search for articles like "Top 10 SaaS companies", "Best fintech startups", etc.
- Example queries: "top B2B SaaS companies Bangalore", "best fintech startups India 2024"
- Aim for 3-5 blog/listing URLs

STEP 2: EXTRACT COMPANIES FROM BLOGS
- Use company_extractor with the URLs from Step 1
- This tool will automatically scrape the URLs and extract companies
- Input format: {{"urls": ["url1", "url2", "url3"], "max_companies": 10}}
- Returns: company name, domain, description, industry, location for each company

STEP 3: FIND EMAILS (DECISION MAKERS)
- For EACH company extracted in Step 2, use email_finder
- Input format: {{"domain": "companyname.com"}}
- This will return a list of emails for that domain
- You must parse the result to find decision-makers (CEOs, CTOs, Founders, VPs)
- If no specific decision-maker found, pick the most senior person available

=== OUTPUT FORMAT ===
Return a JSON with all companies and their contacts:
{{
  "companies": [
    {{
      "name": "Razorpay",
      "domain": "razorpay.com",
      "website": "https://razorpay.com",
      "industry": "Fintech",
      "location": "Bangalore, India",
      "description": "Payment gateway platform",
      "contact": {{
        "email": "contact@razorpay.com",
        "person": "Harshil Mathur",
        "title": "CEO",
        "verified": true
      }}
    }}
  ],
  "total": 3
}}

=== CRITICAL RULES ===
1. ONLY search for blog/listing pages, NOT individual company websites
2. company_extractor handles scraping automatically - just pass URLs
3. ALWAYS use email_finder for EVERY company found
4. Clean domains properly (no www, https, slashes) before passing to email_finder
5. Include ALL companies in output, even if no email found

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
    logger.info("ReAct prompt template initialized with simplified 3-step workflow (email_finder direct).")
    
    # Initialize LLM
    llm = ChatGoogleGenerativeAI(
        model=config.agent.model_name,
        temperature=config.agent.temperature,
        google_api_key=config.api.google_api_key
    )
    logger.info(f"LLM model configured: {config.agent.model_name}")
    
    # Initialize tools
    try:
        gsearch = GoogleSearchTool(config.api.serpapi_key)
        company_extractor = CompanyExtractorTool()
        email_finder = EmailFinderTool()
        
        tools = [gsearch, company_extractor, email_finder]
        logger.info(f"Tools successfully initialized: {[tool.name for tool in tools]}")
        
    except Exception as e:
        logger.error(f"Failed to initialize tools: {e}")
        raise Exception(f"Failed to initialize tools: {e}")
    
    # Create ReAct agent 
    agent = create_react_agent(llm, tools, prompt)
    agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=False, handle_parsing_errors=True)
    logger.info("AgentExecutor created using create_react_agent with integrated scraping workflow.")
    
    return agent_executor