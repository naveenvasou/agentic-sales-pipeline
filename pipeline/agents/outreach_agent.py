"""
Outreach Agent - Synthesizes research and product info to write personalized emails.
"""

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import create_react_agent, AgentExecutor
from langchain_core.prompts import PromptTemplate
from pipeline.tools.outreach import TemplateSelectorTool, EmailPersisterTool
import logging
import json

from pipeline.config import get_config

logging.basicConfig(
    filename='outreach_agent_run.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def create_outreach_agent():
    """
    Creates and returns a LangChain ReAct agent for outreach email generation.
    """
    logger.info("Starting the Outreach Agent creation process.")
    
    config = get_config()
    
    # Initialize tools
    template_selector = TemplateSelectorTool()
    email_persister = EmailPersisterTool()
    
    tools = [template_selector, email_persister]
    
    # Create ReAct prompt
    template = """You are an expert Outreach Copywriter Agent.
        Your goal is to write a highly personalized, effective cold email based on deep research and a product description.

        You have access to the following tools:

        {tools}

        === YOUR TASK ===
        1. Analyze the provided 'research_data' and 'product_description'.
        2. Use `template_selector` to pick the best email framework based on the research signals.
        3. Write the email content following the selected template structure.
        - Infuse specific "personalization_hooks" from the research.
        - Connect the company's needs/news to the 'product_description' value proposition.
        - Keep it under 150 words.
        - Be conversational, not salesy.
        4. Use `email_persister` to save the draft to the database.

        === INPUT DATA ===
        Research Data: {research_data}
        Product Description: {product_description}
        Lead Info: {lead_info}
        Lead ID: {lead_id}

        === CRITICAL RULES ===
        - NEVER make up facts. Use only what's in the research data.
        - If research data is empty/sparse, use a generic "value-based" approach but acknowledge you're reaching out cold.
        - The email MUST be saved to the database using `email_persister`.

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
    
    llm = ChatGoogleGenerativeAI(
        model=config.agent.model_name,
        temperature=0.7, # Higher temp for creativity in writing
        google_api_key=config.api.google_api_key
    )
    
    agent = create_react_agent(llm, tools, prompt)
    agent_executor = AgentExecutor(
        agent=agent, 
        tools=tools, 
        verbose=True,
        handle_parsing_errors=True,
        max_iterations=20,
        max_execution_time=300
    )
    
    return agent_executor
