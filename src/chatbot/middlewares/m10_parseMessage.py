import json
# pyrefly: ignore [missing-import]
from aws_lambda_powertools import Logger

from src.core.models.agent_context import AgentContext
from src.shared.models.message import Message

logger = Logger()

async def middleware(ctx: AgentContext, next_step: callable):
    logger.append_keys(request_id=ctx.raw_record.get("messageId"))
    logger.info({"m10-msg": "10-Message parsing started"})
    try:
        sqs_body = ctx.raw_record.get("body", "{}")
        sns_envelope = json.loads(sqs_body)
        sns_message = sns_envelope.get("Message", "{}")

        ctx.sns_notification = sns_envelope
        ctx.message = Message.model_validate(json.loads(sns_message))
        # logger.info({
        #     "msg": "Successfully parsed message", 
        #     "message_id": ctx.message.id,
        #     "raw_record": ctx.raw_record
        # })
    except Exception as e:
        raise ValueError(f"Failed to parse SNS message: {e}")

    return next_step(ctx)
        
        