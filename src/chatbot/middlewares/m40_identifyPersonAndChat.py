from src.shared.db.repositories.identity import IdentityRepository
from src.core.models.agent_context import AgentContext
# pyrefly: ignore [missing-import]
from aws_lambda_powertools import Logger

from src.shared.db.repositories.user import UserRepository
from src.shared.db.repositories.chat import ChatRepository

logger = Logger()

async def middleware(ctx: AgentContext, next_step: callable):
    logger.append_keys(request_id=ctx.raw_record.get("messageId"))
    logger.info({"m40-msg": "40-Message identify person and chat started"})
    message = ctx.message
    instance = ctx.instance
    is_from_desk = ctx.isAttendant
    channel = ctx.channel
    # logger.info({"msg": "Message and instance identified successfully", "message": message, "instance": instance, "is_from_desk": is_from_desk})

    if not message:
        logger.error("No message found in context")
        raise ValueError("No message found in context")
    if not instance:
        logger.error("No instance found in context")
        raise ValueError("No instance found in context")
    if not channel:
        logger.error("No channel found in context")
        raise ValueError("No channel found in context")
    
    if message.actor == "system":
        person_identifier = message.destiny
    else:
        person_identifier = message.origin
        
    original_identifier = message.metadata.tunnel_originator
    
    if is_from_desk:
        person_identifier = person_identifier.split("@")[0]
    
    userRepo = IdentityRepository(ctx.pgdb)
    chatRepo = ChatRepository(ctx.pgdb)
    try:
        user = await userRepo.get_or_create_identity(
            channel_id=channel.id,
            company_id=instance.company_id,
            external_identifier=person_identifier,
        )
        logger.append_keys(user_id=str(user.id))
        chat = await chatRepo.find_or_create_chat(user.id, instance.id, channel.id)

        if user.bannedAt:
            logger.info({"msg": "User is banned. Stopping pipeline.", "user_id": str(user.id)})
            return

        ctx.user = user
        ctx.chat = chat
        ctx.userIdentifier = person_identifier
        ctx.originalIdentifier = original_identifier
        # logger.info({
        #     "msg": "Person and chat identified successfully", 
        #     "user_id": str(ctx.user.id), 
        #     "chat_id": str(ctx.chat.id),
        #     "person_identifier": person_identifier, 
        #     "original_identifier": original_identifier,
        #     "actor": message.actor,
        #     "is_from_desk": is_from_desk
        # })

    except Exception as e:
        logger.error(f"Error identifying person and chat: {e}")
        raise e
    return next_step(ctx)
        