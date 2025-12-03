from agents import create_lead_generation_agent
import logging
import json
from langchain.callbacks.base import BaseCallbackHandler
from langchain.schema import AgentAction, AgentFinish, LLMResult
from typing import Any

logging.basicConfig(filename='agent_run.log', level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

    
def main():
    """
    The main function to run the interactive lead generation agent.
    """
    print("🤖 Lead Research Agent is ready.")
    print("Type 'exit' or 'quit' to end the session.")
    
    logger.info("Application started. Initializing lead generation agent.")
    try:
        agent_executor = create_lead_generation_agent()
        logger.info("AgentExecutor instance created successfully.")
    except Exception as e:
        logger.critical(f"Failed to create agent: {e}. Exiting.")
        print("An error occurred during agent initialization. Check the logs.")
        return

    while True:
        user_input = input("\nYou: ")
        if user_input.lower() in ["exit", "quit"]:
            print("👋 Goodbye!")
            break

        try:
            logger.info("Invoking the agent.")
            response = agent_executor.invoke({"input": user_input})
            logger.info("Agent execution complete. Output received.")
            print("\nAgent:")
            print(response["output"])
            
        except Exception as e:
            print(f"An error occurred: {e}")

if __name__ == "__main__":
    main()