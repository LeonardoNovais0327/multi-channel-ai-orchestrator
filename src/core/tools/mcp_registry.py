from typing import List, Dict, Optional
from src.shared.db.db_adapter import DBType
from src.core.tools.mcp_client import MCPServerConnection
from src.core.tools.local import LOCAL_TOOLS

class MCPRegistry:
    def __init__(self, pgdb: DBType):
        self.pgdb = pgdb
        
        self.local_tools = LOCAL_TOOLS
        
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
        """Returns unified schema for local and remote tools"""
        tools_list = []

        instance_agent_config = await self.pgdb.get_instance_agent(instance_id, agent_type)
        
        # Local tools schema
        for name, tool_def in self.local_tools.items():
            if name not in instance_agent_config.get('disabled_local_tools', []):
                tools_list.append({
                    "name": tool_def.name,
                    "description": tool_def.description,
                    "inputSchema": tool_def.input_schema.model_dump()
                })
        
        # Remote MCP tools schema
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
        # 1. Check local tools
        if name in self.local_tools:
            return await self.local_tools[name].handler(**args)
        
        # 2. Check remote MCP tools
        if name in self.remote_tool_map:
            server_name = self.remote_tool_map[name]
            conn = self.mcp_servers[server_name]
            result = await conn.call_tool(name, args)
            return result

        return f"Error: Tool {name} not found."

    async def cleanup(self):
        for conn in self.mcp_servers.values():
            await conn.cleanup()
