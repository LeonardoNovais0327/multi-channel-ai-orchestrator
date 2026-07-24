# pyrefly: ignore [missing-import]
from aws_lambda_powertools import Logger
from src.core.models.agent_context import AgentContext
from src.shared.db.repositories.channel import ChannelRepository
from src.shared.db.repositories.instance import InstanceRepository

logger = Logger()

async def middleware(ctx: AgentContext, next_step: callable):
    logger.info({"m20-msg": "20-Message identity check started"})
    
    # Pega as IDs pré-resolvidas que vieram no envelope da fila
    pre_resolved = getattr(ctx, "pre_resolved_ids", {})
    channel_id = pre_resolved.get("channel_id")
    instance_id = pre_resolved.get("instance_id")
    
    if not channel_id or not instance_id:
        logger.error({"msg": "Missing envelope context data"})
        raise ValueError("Background execution context is missing pre_resolved_ids")

    # 1. Hidrata o Canal (Query rápida por ID primária)
    channel_repo = ChannelRepository(ctx.pgdb)
    ctx.channel = await channel_repo.get_by_id(channel_id)
    
    # 2. Hidrata a Instância (Query rápida por ID primária)
    instance_repo = InstanceRepository(ctx.pgdb)
    ctx.instance = await instance_repo.get_by_id(instance_id)
    
    logger.info({"msg": "Channel and Instance Found", "channel": channel_id})

    return await next_step(ctx)