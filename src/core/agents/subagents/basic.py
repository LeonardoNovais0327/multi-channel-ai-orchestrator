from src.core.agents.base import BaseAgent

class BasicAgent(BaseAgent):
    async def initialize(self):
        await self.mcp.register_mcp_server()
        self.enabled_tools = await self.mcp.list_enabled_tools(
            agent_type=self.agent_type,
        )
        self.master_prompt = self.ctx.instance.master_prompt
        
