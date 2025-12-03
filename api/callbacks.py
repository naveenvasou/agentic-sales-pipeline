import asyncio
from typing import Any, Dict, List, Optional
from uuid import UUID
from langchain.callbacks.base import AsyncCallbackHandler
from langchain.schema import AgentAction, AgentFinish, LLMResult

class StreamingCallbackHandler(AsyncCallbackHandler):
    """Callback handler for streaming agent events to a queue."""

    def __init__(self, queue: asyncio.Queue):
        self.queue = queue

    async def on_llm_start(
        self, serialized: Dict[str, Any], prompts: List[str], **kwargs: Any
    ) -> None:
        """Run when LLM starts running."""
        # Frontend has a loading indicator, so we don't need a generic "Thinking" message
        # which duplicates the actual thought log that comes later.
        pass

    async def on_llm_new_token(self, token: str, **kwargs: Any) -> None:
        """Run on new LLM token. Only available when streaming is enabled."""
        # We might not need this if we are just showing steps, but good to have.
        pass

    async def on_tool_start(
        self, serialized: Dict[str, Any], input_str: str, **kwargs: Any
    ) -> None:
        """Run when tool starts running."""
        print(f"[CALLBACK] on_tool_start: {serialized.get('name')}")
        await self.queue.put({
            "type": "tool_start",
            "tool": serialized.get("name"),
            "input": input_str
        })

    async def on_tool_end(self, output: str, **kwargs: Any) -> None:
        """Run when tool ends running."""
        print(f"[CALLBACK] on_tool_end")
       # Truncate output if it's too long for the UI stream, or send full if needed.
        # For now, let's send it all, frontend can truncate.
        await self.queue.put({
            "type": "tool_end",
            "output": output
        })

    # async def on_agent_action(self, action: AgentAction, **kwargs: Any) -> None:
    #     """Run on agent action."""
    #     await self.queue.put({
    #         "type": "agent_action",
    #         "tool": action.tool,
    #         "tool_input": action.tool_input,
    #         "log": action.log
    #     })

    async def on_agent_finish(self, finish: AgentFinish, **kwargs: Any) -> None:
        """Run on agent end."""
        await self.queue.put({
            "type": "agent_finish",
            "output": finish.return_values["output"]
        })
