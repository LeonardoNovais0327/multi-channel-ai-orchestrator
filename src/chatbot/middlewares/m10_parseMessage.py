import json
from aws_lambda_powertools import Logger

from src.chatbot.middlewares.m00_base import AgentContext

logger = Logger()

async def middleware(ctx: AgentContext, next_step: callable):
    """
    Parse SNS body and extract core message
    """
    logger.append_keys(request_id=ctx.raw_record.get("messageId"))
    try:
        sqs_body = ctx.raw_record.get("body", "{}")
        sns_message = sqs_body.get("Message", "{}")

        ctx.sns_notification = json.loads(sqs_body)
        ctx.message = json.loads(sns_message)
        logger.info({
            "msg": "Successfully parsed message", 
            "message_id": ctx.message.get("id") if isinstance(ctx.message, dict) else getattr(ctx.message, "id", None),
            "raw_record": ctx.raw_record
        })
    except Exception as e:
        raise ValueError(f"Failed to parse SNS message: {e}")

    return next_step(ctx)
        
        