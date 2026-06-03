# pyrefly: ignore [missing-import]
from aws_lambda_powertools import Logger

from src.chatbot.middlewares.config import PIPELINE
from src.core.models.agent_context import AgentContext

from src.shared.db.db_client import get_connection

logger = Logger(service="processMessage")
# tracer = Tracer(service="processMessage")

import asyncio
def process_message(event, context):
    """
    Cuidado: o aws chama essa função SINCRONA
    """
    return asyncio.run(_async_process_message(event, context))

async def _async_process_message(event, context):
    records = event.get("Records", [])
    logger.info(f"Received {len(records)} records")

    failed_results = []
    conn = await get_connection()
    for record in records:
        try:
            await _process_single_record(record, conn)
        except Exception as e:
            logger.error(f"Error processing record: {record}", exc_info=True)
            failed_results.append(record)
    
    await conn.close()

    return {
        "batchItemFailures": [{"itemIdentifier": record["messageId"]} for record in failed_results] 
    }

async def _process_single_record(record, pgdb):
    ctx = AgentContext(raw_record=record, pgdb=pgdb)
    try:
        await PIPELINE(ctx)
    finally:
        if ctx.agent:
            await ctx.agent.close_all_connections()
    
            



