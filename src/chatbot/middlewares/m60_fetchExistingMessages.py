from src.core.models.agent_context import AgentContext

# pyrefly: ignore [missing-import]
from aws_lambda_powertools import Logger
from src.shared.db.repositories.message import MessageRepository
import datetime

logger = Logger()

async def middleware(ctx: AgentContext, next_step: callable):
    logger.append_keys(request_id=ctx.raw_record.get("messageId"))
    logger.info({"m60-msg": "60-Message fetching existing messages started"})
    if ctx.user:
        logger.append_keys(user_id=str(ctx.user.id))
        
    message = ctx.message
    chat = ctx.chat
        
    if not chat:
        logger.error("No chat found in context")
        raise ValueError("No chat found in context")
    
    if not message:
        logger.error("No message found in context")
        raise ValueError("No message found in context")
    
    message_repo = MessageRepository(ctx.pgdb)
    try:
        existing_messages = await message_repo.fetch_messages(chat.id)
        logger.info({"m60-msg": "Existing messages fetched successfully", "chat_id": str(chat.id), "count": len(existing_messages)})
        existing_messages_between_user_and_system = [msg for msg in existing_messages if msg.actor in ['user', 'assistant']]
        logger.info({"m60-msg": "Existing messages between user and system fetched successfully", "chat_id": str(chat.id), "count": len(existing_messages_between_user_and_system)})
        current_message = [
            msg for msg in existing_messages 
            if str(msg.id) == str(message.id) or (message.metadata.unique_id and msg.metadata.unique_id == message.metadata.unique_id)
        ]
        logger.info({"m60-msg": "Current message found in context", "chat_id": str(chat.id), "count": len(current_message)})

        # logger.info({
        #     "msg": "Current message found in context", 
        #     "current_id": message.id,
        #     "existing_messages": existing_messages,
        #     "existing_messages_between_user_and_system": existing_messages_between_user_and_system,
        #     "current_message": current_message
        # })

        if not current_message:
            raise ValueError("No current message found in context")
        
        newer_message = [msg for msg in existing_messages_between_user_and_system if msg.created_at > current_message[0].created_at]
        if newer_message:
            logger.info({"msg": "Ignoring message because there is a newer message in the chat"})
            return

        ctx.existingMessages = existing_messages
        ctx.startedProcessingAt = datetime.datetime.now() if hasattr(datetime, "datetime") else datetime.now()
        # logger.info({
        #     "msg": "Existing messages fetched and set in context",
        #     "chat_id": str(chat.id),
        #     "count": len(existing_messages)
        # })
    except Exception as e:
        logger.error(f"Error fetching existing messages: {e}")
        raise ValueError(f"Failed to fetch existing messages: {e}")
        
    return next_step(ctx)
        