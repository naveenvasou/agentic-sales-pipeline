import sys
import os
import asyncio
import logging
import json
from typing import Dict, Any, List

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

# Add the project root to sys.path to allow importing pipeline modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from pipeline.workflow import app as workflow_app, OverallState
from pipeline.config import get_config
from pipeline.database import init_database
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.pydantic_v1 import BaseModel, Field

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

@app.on_event("startup")
async def startup_event():
    init_database()

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Supervisor Agent Setup ---
class SupervisorOutput(BaseModel):
    action: str = Field(description="Action to take: 'greeting', 'ask_info', or 'execute_workflow'")
    response: str = Field(description="Response to the user")
    query: str = Field(description="Extracted search query for the workflow", default="")
    product_description: str = Field(description="Extracted product description", default="")

supervisor_prompt = ChatPromptTemplate.from_messages([
    ("system", """You are the Supervisor for an Agentic Sales Pipeline.
    Your goal is to help the user run a sales research workflow.
    
    The workflow requires two inputs:
    1. A search query (e.g., "Find AI companies in Bangalore")
    2. A product description (what the user is selling).
    
    Analyze the user's message and decide the next action:
    - If the user says "hi", "hello", etc., return action='greeting' and a welcoming message.
    - If the user provides a query but NO product description, return action='ask_info' and ask for the product description.
    - If the user provides BOTH (or adds the missing one), return action='execute_workflow' with the extracted 'query' and 'product_description'.
    
    Maintain context if possible (though for this simple version, we might just look at the current message).
    If the user just gives a product description after you asked, assume the previous query is implied (or ask for it if missing).
    
    You MUST respond with valid JSON in this exact format:
    {{
        "action": "greeting" | "ask_info" | "execute_workflow",
        "response": "your response message here",
        "query": "extracted query or empty string",
        "product_description": "extracted product description or empty string"
    }}
    Output JSON only.
    """),
    ("user", "{input}")
])

config = get_config()
# Use ChatGoogleGenerativeAI instead of ChatOpenAI
supervisor_llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash-lite",
    google_api_key=config.api.google_api_key,
    temperature=0.7
)
supervisor_chain = supervisor_prompt | supervisor_llm | JsonOutputParser(pydantic_object=SupervisorOutput)

@app.get("/")
async def root():
    return {"message": "Agentic Sales Pipeline API is running"}

# --- Log Streaming Setup ---
class LogQueueHandler(logging.Handler):
    def __init__(self, log_queue: asyncio.Queue):
        super().__init__()
        self.log_queue = log_queue

    def emit(self, record):
        try:
            msg = self.format(record)
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                loop = None
            
            if loop and loop.is_running():
                loop.call_soon_threadsafe(self.log_queue.put_nowait, msg)
        except Exception:
            self.handleError(record)

@app.websocket("/ws/chat")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    
    # Simple session state
    session_state = {
        "query": None,
        "product_description": None,
        "leads": []
    }
    
    # Setup Log Streaming
    log_queue = asyncio.Queue()
    log_handler = LogQueueHandler(log_queue)
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    log_handler.setFormatter(formatter)
    
    # Attach to root logger to catch everything
    root_logger = logging.getLogger()
    root_logger.addHandler(log_handler)
    
    async def stream_logs():
        try:
            while True:
                log_entry = await log_queue.get()
                await websocket.send_json({
                    "type": "log",
                    "log": log_entry
                })
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"Log streaming error: {e}")

    log_task = asyncio.create_task(stream_logs())
    
    try:
        while True:
            data = await websocket.receive_text()
            logger.info(f"Received message: {data}")
            
            # 1. Run Supervisor
            try:
                # Context injection (simple hack for now)
                context_input = data
                if session_state["query"]:
                    context_input += f"\n(Context: Previous Query='{session_state['query']}')"
                
                result = await supervisor_chain.ainvoke({"input": context_input})
                action = result.get("action", "greeting")
                response = result.get("response", "I'm not sure how to help with that.")
                
                # Update session state
                if result.get("query"):
                    session_state["query"] = result["query"]
                if result.get("product_description"):
                    session_state["product_description"] = result["product_description"]
                
                logger.info(f"Supervisor decision: {action}")
                
                if action in ["greeting", "ask_info"]:
                    # Send text response
                    await websocket.send_json({
                        "type": "agent_finish",
                        "output": response
                    })
                    
                elif action == "execute_workflow":
                    # Send confirmation
                    await websocket.send_json({
                        "type": "agent_action",
                        "log": f"Thought: {response}"
                    })
                    
                    # 2. Run Workflow
                    initial_state = OverallState(
                        query=session_state["query"],
                        product_description=session_state["product_description"],
                        leads=[],
                        final_results=[]
                    )
                    
                    # Stream events
                    async for event in workflow_app.astream_events(initial_state, version="v1"):
                        kind = event["event"]
                        
                        # Map LangGraph events to frontend AgentEvent
                        if kind == "on_chat_model_start":
                            # Optional: Show thinking
                            pass
                        elif kind == "on_tool_start":
                            await websocket.send_json({
                                "type": "tool_start",
                                "tool": event["name"],
                                "input": json.dumps(event["data"].get("input"))
                            })
                        elif kind == "on_tool_end":
                            await websocket.send_json({
                                "type": "tool_end",
                                "tool": event["name"],
                                "output": str(event["data"].get("output"))
                            })
                        elif kind == "on_chain_end":
                            node_name = event["name"]
                            data = event["data"]
                            output = data.get("output")
                            input_data = data.get("input")

                            # 1. Lead Research Completed
                            if "lead_research_node" in node_name:
                                if output and "leads" in output:
                                    new_leads = output["leads"]
                                    # Initialize leads in session state with full details
                                    session_state["leads"] = [
                                        {
                                            "name": l.get("name"),
                                            "domain": l.get("domain"),
                                            "status": "researching",
                                            "email": l.get("contact", {}).get("email"),
                                            "research_summary": l.get("description"), # Initial summary from lead research
                                            "lead_info": l # Store full info
                                        }
                                        for l in new_leads
                                    ]
                                    
                                    await websocket.send_json({
                                        "type": "state_update",
                                        "state": {
                                            "leads": session_state["leads"],
                                            "stats": {"total_leads": len(session_state["leads"])}
                                        }
                                    })

                            # 2. Deep Research Completed
                            elif "deep_research_node" in node_name:
                                company_name = input_data.get("company_name") if input_data else None
                                if company_name and output:
                                    # Update lead in session_state
                                    if "leads" not in session_state: session_state["leads"] = []
                                    
                                    for lead in session_state["leads"]:
                                        if lead["name"] == company_name:
                                            lead["status"] = output.get("status", "researched")
                                            # Add simple summary
                                            if "research_data" in output:
                                                lead["research_data"] = output["research_data"]
                                                lead["research_summary"] = output["research_data"].get("summary", "Research data collected.")
                                            break
                                    
                                    # Send update
                                    await websocket.send_json({
                                        "type": "state_update",
                                        "state": {
                                            "leads": session_state["leads"],
                                            "stats": {
                                                "total_leads": len(session_state["leads"]),
                                                "researched": sum(1 for l in session_state["leads"] if l["status"] in ["researched", "outreach_ready", "completed"])
                                            }
                                        }
                                    })

                            # 3. Outreach Completed
                            elif "outreach_node" in node_name:
                                company_name = input_data.get("company_name") if input_data else None
                                if company_name and output:
                                    if "leads" not in session_state: session_state["leads"] = []

                                    for lead in session_state["leads"]:
                                        if lead["name"] == company_name:
                                            lead["status"] = output.get("status", "completed")
                                            if "outreach_email" in output:
                                                email_content = output["outreach_email"]
                                                # Try to parse if it looks like JSON
                                                try:
                                                    if isinstance(email_content, str) and email_content.strip().startswith('{'):
                                                        email_json = json.loads(email_content)
                                                        lead["outreach_email"] = {
                                                            "subject": email_json.get("subject", "No Subject"),
                                                            "body": email_json.get("body", str(email_json))
                                                        }
                                                    else:
                                                        lead["outreach_email"] = {
                                                            "subject": "Draft Email",
                                                            "body": str(email_content)
                                                        }
                                                except:
                                                    lead["outreach_email"] = {
                                                        "subject": "Draft Email",
                                                        "body": str(email_content)
                                                    }
                                            break
                                    
                                    await websocket.send_json({
                                        "type": "state_update",
                                        "state": {
                                            "leads": session_state["leads"],
                                            "stats": {
                                                "total_leads": len(session_state["leads"]),
                                                "researched": sum(1 for l in session_state["leads"] if l["status"] in ["researched", "outreach_ready", "completed"]),
                                                "emails_drafted": sum(1 for l in session_state["leads"] if l.get("outreach_email"))
                                            }
                                        }
                                    })

                    # Final completion
                    await websocket.send_json({
                        "type": "agent_finish",
                        "output": "Workflow completed! Check the sidebar for results."
                    })
                    
            except Exception as e:
                logger.error(f"Error processing request: {e}", exc_info=True)
                await websocket.send_json({
                    "type": "error",
                    "message": str(e)
                })
            
    except WebSocketDisconnect:
        logger.info("Client disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        # Cleanup
        root_logger.removeHandler(log_handler)
        log_task.cancel()
        try:
            await log_task
        except asyncio.CancelledError:
            pass