from src.core.models.agent_context import AgentContext
# pyrefly: ignore [missing-import]
from aws_lambda_powertools import Logger

from src.chatbot.services.prompt_services import build_chat_messages 

logger = Logger()

async def middleware(ctx: AgentContext, next_step: callable):
    logger.append_keys(request_id=ctx.raw_record.get("messageId"))
    logger.info({"m70-msg": "70-Message building chat messages started"})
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
        ctx.chat_messages = await build_chat_messages(
            instance,
            chat,
            user,
            messages=existing_messages
        )
        logger.info({
            "msg": "70-Chat messages built successfully",
            "chat_id": str(chat.id),
            "count": len(ctx.chat_messages),
            # "messages": ctx.chat_messages
        })
    except Exception as e:
        logger.error(f"Error building chat messages: {e}")
        raise ValueError(f"Failed to build chat messages: {e}")
    return next_step(ctx)