from typing import Dict
from src.core.tools.types import LocalTool, ToolInputSchema

async def _handoff_tool_handler(**kwargs):
    pass

async def _end_conversation_tool_handler(**kwargs):
    pass

transfer_to_agent = LocalTool(
    name="transfer_to_agent",
    description="Transfer the conversation to a human agent.",
    input_schema=ToolInputSchema(
        type="object",
        properties={},
        required=[]
    ),
    handler=_handoff_tool_handler
)

end_conversation = LocalTool(
    name="end_conversation",
    description="End the current conversation.",
    input_schema=ToolInputSchema(
        type="object",
        properties={},
        required=[]
    ),
    handler=_end_conversation_tool_handler
)

LOCAL_TOOLS: Dict[str, LocalTool] = {
    "transfer_to_agent": transfer_to_agent,
    "end_conversation": end_conversation,
}
