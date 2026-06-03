from typing import Any
from types import SimpleNamespace
from src.core.engine.ai_client import AiEngine
from src.core.tools.mcp_registry import MCPRegistry
from src.core.memory.memory_client import MemoryClient
from src.core.models.agent_context import AgentContext

# pyrefly: ignore [missing-import]
from aws_lambda_powertools import Logger

logger = Logger()

class BaseAgent:
    def __init__(self, ctx: AgentContext, agent_type: str = "BASIC"):
        self.ctx = ctx
        self.ai = AiEngine(model=ctx.instance.props.model)
        self.mcp= MCPRegistry(ctx)
        self.memory = MemoryClient(chat_id=ctx.chat.id, user_id=ctx.user.id, pgdb=ctx.pgdb)
        self.agent_type = agent_type

        self.master_prompt = ""
        self.enabled_tools = []
        self._connections_closed = False

    async def close_all_connections(self):
        if not self._connections_closed:
            await self.mcp.cleanup()
            self._connections_closed = True
        
    async def run(
        self, 
        with_tools=True
    ) -> tuple[Any, bool]:
    # Returns the Completion plus a flag indicating if the completion calls for tools or not
        # logger.info(f"run agent: {self.agent_type}")
        try:
            memory_limit = self.ctx.instance.props.memory_limit or 15
        except AttributeError:
            memory_limit = 15
        memory = await self.memory.assemble_memory(
            master_prompt=self.master_prompt,
            chat_messages=self.ctx.chat_messages,
            limit=memory_limit,
        )
        # logger.info(f"Memory assembled: {memory}")

        for i in range(5):
            logger.info(f"Running completion in loop number {i}")
            response = await self.ai.get_messages_completion(
                tools=self.enabled_tools if with_tools else None, 
                memory=memory, 
            )
            # logger.info({"Completion Response": response.content})

            return response


        return SimpleNamespace(content="There was an error processing your request.")