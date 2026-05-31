from typing import List, Dict, Optional
from src.shared.db.db_adapter import DBType
from src.core.tools.mcp_client import MCPServerConnection
from src.core.models.agent_context import AgentContext

class MCPRegistry:
    def __init__(self, ctx: AgentContext):
        self.ctx = ctx
        self.mcp_servers: Dict[str, MCPServerConnection] = {}
        self.remote_tool_map = {}  # mapping: tool_name -> server_name

    async def register_mcp_server(self, name: str, command: str, args: list[str], env: Optional[dict] = None):
        """Connects to a new MCP server and caches its tools"""
        conn = MCPServerConnection(command, args, env)
        await conn.connect()
        self.mcp_servers[name] = conn
        
        tools = await conn.list_tools()
        for t in tools:
            self.remote_tool_map[t.name] = name

    async def list_enabled_tools(
        self, 
        instance_id: str,
        agent_type: str,
    ) -> List[dict]:
        tools_list = []
        instance_agent_config = await self.pgdb.get_instance_agent(instance_id, agent_type)
        for server_name, conn in self.mcp_servers.items():
            mcp_tools = await conn.list_tools()
            for t in mcp_tools:
                if name not in instance_agent_config.get('enabled_remote_tools', []):
                    tools_list.append({
                        "name": t.name,
                        "description": t.description,
                        "inputSchema": t.inputSchema
                    })
                
        return tools_list

    async def call_tool(self, name: str, args: dict):
        meta = self.build_mcp_metadata()
        if name in self.remote_tool_map:
            server_name = self.remote_tool_map[name]
            conn = self.mcp_servers[server_name]
            result = await conn.call_tool(name, args, meta=meta)
            return result

        return f"Error: Tool {name} not found."

    async def cleanup(self):
        for conn in self.mcp_servers.values():
            await conn.cleanup()

    def build_mcp_metadata(self) -> dict:
        return {
            "originalIdentifier": self.ctx.originalIdentifier,
            "personIdentifier": str(self.ctx.user.id) if self.ctx.user else "",
            "instance": {
                "id": str(self.ctx.instance.id),
                "name": self.ctx.instance.name,
                "company_id": str(self.ctx.instance.company_id),
                "props": self.ctx.instance.props
            } if self.ctx.instance else None,
            "conversation": {
                "id": str(self.ctx.chat.id),
                "status": self.ctx.chat.status,
                "props": self.ctx.chat.props
            } if self.ctx.chat else None,
            "fromId": str(self.ctx.user.id) if self.ctx.user else "",
        }
