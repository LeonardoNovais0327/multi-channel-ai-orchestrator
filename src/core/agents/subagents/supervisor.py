from src.core.agents.base import BaseAgent

class SupervisorAgent(BaseAgent):
    async def initialize(self):
        self.enabled_tools = await self.mcp.list_enabled_tools(instance_id=self.ctx.instance.id)
        
