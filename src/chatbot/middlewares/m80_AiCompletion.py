from pydantic import json_schema
from aws_lambda_powertools import Logger

from src.core.models.agent_context import AgentContext
from src.core.agents.factory import AgentFactory

logger = Logger()

async def middleware(ctx: AgentContext, next_step: callable):
    logger.append_keys(request_id=ctx.raw_record.get("messageId"))
    logger.info({"m80-msg": "80-Message completing started"})
    
    instance = ctx.instance
    if not instance:
        logger.error("No instance found in context")
        raise ValueError("No instance found in context")
    messages = ctx.chat_messages
    if not messages:
        logger.error("No messages found in context")
        raise ValueError("No messages found in context")
    
    if not ctx.chat:
        logger.error("No chat found in context")
        raise ValueError("No chat found in context")
    
    try:
        agent = await AgentFactory.create_agent(ctx)
        response = await agent.run()
        
        ctx.completion = response
        from src.core.models.core_messages import CoreAssistantMessage
        from src.shared.models.message import LLMRole
        if isinstance(response, str):
            raise ValueError(response)
            
        ctx.completion = response
        ctx.chat_messages.append(
            CoreAssistantMessage(
                role=LLMRole.assistant,
                content=response.content or ""
            )
        )

        # from types import SimpleNamespace
        # response = SimpleNamespace(content="Ainda não implementado")

        # ctx.completion = response
        # from src.shared.models.message import Message, LLMRole, MessageMetadata
        # from typing import Literal
        # mock_message = Message(
        #     id="mock_message",
        #     origin=ctx.botMessagingId or "bot",
        #     destiny=ctx.userIdentifier or "user",
        #     actor=LLMRole.assistant,
        #     content=response.content,
        #     type="text/plain",
        #     metadata=MessageMetadata(
        #         message_emitter=LLMRole.assistant,
        #         tool_call_id=None
        #     )
        # ) 
        # ctx.chat_messages.append(mock_message)

        logger.info({
            "msg": "Completion generated successfully",
            "chat_id": str(ctx.chat.id),
            "user_id": str(ctx.user.id),
            "completion": response
        })
    except Exception as e:
        logger.error(f"Error generating completion: {e}")
        raise ValueError(f"Failed to generate completion: {e}")
    return next_step(ctx)

        
            