from aws_lambda_powertools import Logger
from src.core.models.agent_context import AgentContext

logger = Logger()

async def middleware(ctx: AgentContext, next_step: callable):
    logger.append_keys(request_id=ctx.raw_record.get("messageId"))
    logger.info({"m100-msg": "100-Message send and save reply started"})

    
    