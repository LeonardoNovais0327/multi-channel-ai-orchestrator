# pyrefly: ignore [missing-import]
from aws_lambda_powertools import Logger
from urllib.parse import unquote

from src.core.models.agent_context import AgentContext

from src.shared.db.repositories.instance import InstanceRepository

logger = Logger()

async def middleware(ctx: AgentContext, next_step: callable):
    logger.append_keys(request_id=ctx.raw_record.get("messageId"))
    logger.info({"m20-msg": "20-Message identify instance or attendant started"})
    message = ctx.message
    if not message:
        logger.error({"msg": "No message found in context"})
        raise ValueError("No message found in context")

    if message.actor == 'system':
        botMessagingId = message.origin
        contactIdentification = message.destiny
    else:
        botMessagingId = message.destiny
        contactIdentification = unquote(message.origin) # decodeURI?

    instance_repo = InstanceRepository(ctx.pgdb)
    try:
        instance = await instance_repo.get_instance_for_contact(
            bot_id= botMessagingId,
            contact_id=contactIdentification
        )
        ctx.instance = instance
        ctx.botMessagingId = botMessagingId
        ctx.isAttendant = '@attendant.messaging' in message
        # logger.info({
        #     "msg": "Instance and attendant identified successfully",
        #     "botMessagingId": botMessagingId,
        #     "contactIdentification": contactIdentification,
        #     "actor": message.actor,
        #     "instance_id": str(ctx.instance.id),
        #     "isAttendant": ctx.isAttendant
        # })
    except Exception as e:
        logger.error(f"Error identifying instance or attendant: {e}")
        raise ValueError(f"Failed to identify instance or attendant: {e}")

    return next_step(ctx)