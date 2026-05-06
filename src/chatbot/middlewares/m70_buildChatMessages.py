from src.core.models.agent_context import AgentContext
from aws_lambda_powertools import Logger

logger = Logger()

async def middleware(ctx: AgentContext, next_step: callable):
    logger.append_keys(request_id=ctx.raw_record.get("messageId"))
    instance = ctx.instance
    if not instance:
        logger.error("No instance found in context")
        raise ValueError("No instance found in context")
    user = ctx.user
    if not user:
        logger.error("No user found in context")
        raise ValueError("No user found in context")
    chat = ctx.chat
    if not chat:
        logger.error("No chat found in context")
        raise ValueError("No chat found in context")
    existing_messages = ctx.existingMessages
    if not existing_messages:
        logger.error("No existing messages found in context")
        raise ValueError("No existing messages found in context")
    

    try:
        ctx.chat_messages = await buildChatMessages(
            instance,
            user,
            chat,
            messages=existing_messages
        )
        logger.info({
            "msg": "Chat messages built successfully",
            "chat_id": str(chat.id),
            "count": len(ctx.chat_messages)
        })
    except Exception as e:
        logger.error(f"Error building chat messages: {e}")
        raise ValueError(f"Failed to build chat messages: {e}")
    return next_step(ctx)