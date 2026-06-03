from contextlib import AsyncExitStack
from typing import Optional
# pyrefly: ignore [missing-import]
from mcp import ClientSession
# pyrefly: ignore [missing-import]
from mcp.client.streamable_http import streamablehttp_client
# pyrefly: ignore [missing-import]
from aws_lambda_powertools import Logger
import json

logger = Logger()


class MCPServerConnection:
    """Wrapper for a single external MCP server"""
    def __init__(
        self,
        command: str,
        args: list[str],
        env: Optional[dict] = None,
    ):
        self._command = command
        self._args = args
        self._env = env
        self._session: Optional['ClientSession'] = None
        self._exit_stack: AsyncExitStack = AsyncExitStack()

    async def connect(self):
        _stdio, _write, _ = await self._exit_stack.enter_async_context(
            streamablehttp_client(self._command)
        )
        self._session = await self._exit_stack.enter_async_context(
            ClientSession(_stdio, _write)
        )
        await self._session.initialize()


    def session(self) -> 'ClientSession':
        if self._session is None:
            raise ConnectionError(
                "Client session not initialized. Call connect first."
            )
        return self._session

    async def list_tools(self) -> list:
        result = await self.session().list_tools()
        return result.tools

    async def call_tool(
        self, 
        tool_name: str, 
        tool_input: dict, 
        meta: Optional[dict] = None
    ):
        mcp_response = await self.session().call_tool(tool_name, tool_input, meta=meta)
        if mcp_response.isError:
            logger.error(f"MCP Tool '{tool_name}' failed execution. Response: {mcp_response.content}")
            raise RuntimeError(f"Tool {tool_name} failed: {mcp_response.content}")


        if mcp_response.structuredContent:
            return mcp_response.structuredContent

        parsed_results = []
        for block in mcp_response.content:
            if hasattr(block, "text"):
                text_content = block.text
                try:
                    parsed_results.append(json.loads(text_content))
                except (json.JSONDecodeError, TypeError):
                    parsed_results.append(text_content)
            
            elif hasattr(block, "model_dump"):
                parsed_results.append(block.model_dump())
            else:
                # Absolute fallback
                parsed_results.append(str(block))

        # 3. Normalize output shape: return single item if list length is 1
        if len(parsed_results) == 1:
            return parsed_results[0]

    async def cleanup(self):
        await self._exit_stack.aclose()
        self._session = None