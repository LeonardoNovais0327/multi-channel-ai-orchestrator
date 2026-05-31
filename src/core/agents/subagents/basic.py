from src.core.agents.base import BaseAgent

class BasicAgent(BaseAgent):
    async def initialize(self):
        self.enabled_tools = await self.mcp.list_enabled_tools(instance_id=self.ctx.instance.id)
        self.master_prompt = self.ctx.instance.master_prompt
        
