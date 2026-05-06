from src.core.engine.ai_client import AIClient
from src.core.tools.mcp_registry import MCPRegistry
from src.core.memory.memory_client import MemoryClient
from src.core.models.agent_context import AgentContext

class BaseAgent:
    def __init__(self, ctx: AgentContext, agent_type: str = "SUPERVISOR"):
        self.ctx = ctx
        self.ai = AIClient(model=ctx.instance.model)
        self.mcp= MCPRegistry(ctx.pgdb)
        self.memory = MemoryClient(ctx.pgdb, ctx.user.id, ctx.chat.id)
        self.agent_type = agent_type

        self.system_prompt = ""
        self.enabled_tools = []

    async def run(self):
        self.enabled_tools = await self.mcp.list_enabled_tools(instance_id=self.ctx.instance.id, type=self.agent_type)
        memory = await self.memory.assemble_memory(
            system_prompt=self.system_prompt,
            new_input= self.ctx.message,
            chat_messages=self.ctx.chat_messages,
            limit=self.ctx.instance.props.memory_limit or 15,
        )

        for _ in range(5):
            response = await self.ai.get_messages_completion(
                tools=self.enabled_tools, 
                memory=memory, 
            )

            if response.content:
                return response

            if response.tool_calls:
                memory.append(response.raw_message)
                for tool_call in response.tool_calls:
                    result = await self.mcp.execute_tool(tool_call)

                    memory.append({
                        "role": "tool",
                        "tool_call_id": tool_call["id"],
                        "content": str(result)
                    })


        return "There was an error processing your request."