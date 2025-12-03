import asyncio
import os
import sys

# Add project root to path
sys.path.append(os.getcwd())

from pipeline.workflow import app as workflow_app, OverallState

async def main():
    initial_state = OverallState(
        query="Find AI companies in Bangalore",
        product_description="AI Sales Agent",
        leads=[],
        final_results=[]
    )
    
    print("Starting workflow...")
    async for event in workflow_app.astream_events(initial_state, version="v1"):
        kind = event["event"]
        name = event["name"]
        print(f"Event: {kind} - Name: {name}")
        if kind == "on_tool_start":
            print(f"  -> Tool Input: {event['data'].get('input')}")
        elif kind == "on_tool_end":
            print(f"  -> Tool Output: {event['data'].get('output')}")

if __name__ == "__main__":
    asyncio.run(main())
