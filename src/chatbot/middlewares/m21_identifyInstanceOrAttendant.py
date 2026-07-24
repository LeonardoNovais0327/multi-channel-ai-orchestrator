# pyrefly: ignore [missing-import]
from aws_lambda_powertools import Logger
from urllib.parse import unquote

from src.core.models.agent_context import AgentContext

from src.shared.db.repositories.instance import InstanceRepository

logger = Logger()

async def middleware(ctx: AgentContext, next_step: callable):
    logger.append_keys(request_id=ctx.raw_record.get("messageId"))
    logger.info({"m21-msg": "21-Message identify if is attendant started"})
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

   
    try:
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
        logger.error(f"Error identifying if is attendant: {e}")
        raise ValueError(f"Failed to identify if is attendant: {e}")

    return next_step(ctx)