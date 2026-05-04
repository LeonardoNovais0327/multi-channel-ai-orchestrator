from typing import List
from src.shared.models.message import Message
from src.core.tools.mcp_registry import MCPRegistry
from src.core.engine.ai_client import AIClient
from src.core.memory.memory_client import MemoryClient

class Orchestrator:
    def __init__(self, ctx, model_name: str):
        self.ctx = ctx
        self.ai = AIClient(model=model_name)
        self.mcp= MCPRegistry(ctx.pgdb)
        self.memory = MemoryClient(ctx.pgdb, ctx.user.id, ctx.chat.id)

    async def run(self):
        tools = await self.mcp.list_enabled_tools(instance_id=self.ctx.instance.id)
        memory = await self.memory.assemble_memory(
            system_prompt=self.ctx.instance.master_prompt,
            new_input= self.ctx.message,
            chat_messages=self.ctx.chat_messages
        )

        for _ in range(5):
            response = await self.ai.get_messages_completion(
                messages=self.ctx.chat_messages, 
                tools=tools, 
                system_prompt=self.ctx.instance.master_prompt, 
                memory=memory, 
                new_message=self.ctx.message
            )
            if response.content:
                return response.content

        return response