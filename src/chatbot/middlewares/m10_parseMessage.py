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
        sns_envelope = json.loads(sqs_body) if isinstance(sqs_body, str) else sqs_body
        sns_message = sns_envelope.get("Message", "{}")

        event = json.loads(sns_message) if isinstance(sns_message, str) else sns_message
        ctx.pre_resolved_ids = event.get("context", {})

        ctx.sns_notification = sns_envelope
        msg_data = event.get("message", {})
        if isinstance(msg_data, str):
            msg_data = json.loads(msg_data)

        ctx.message = Message.model_validate(msg_data)
        # logger.info({
        #     "msg": "Successfully parsed message", 
        #     "message_id": ctx.message.id,
        #     "raw_record": ctx.raw_record
        # })
    except Exception as e:
        raise ValueError(f"Failed to parse SNS message: {e}")

    return next_step(ctx)
        
        