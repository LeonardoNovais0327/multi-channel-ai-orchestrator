from aws_lambda_powertools import Logger, SQSHandler
from aws_lambda_powertools.middleware_factory import lambda_handler_decorator

from src.chatbot.middlewares.config import PIPELINE
from src.chatbot.middlewares.m00_base import AgentContext

from shared.db.db_client import get_connection

logger = Logger(service="processMessage")
# tracer = Tracer(service="processMessage")

import asyncio
def messageProcessor(event):
    """
    CU idado: o aws chama essa função SINCRONA
    """
    return asyncio.run(_async_process_message(event))

def _async_process_message(event) -> SQSHandler:
    records = event.get("Records", [])
    logger.info(f"Recieved {len(records)} records")

    failed_results = []
    conn = get_connection()
    for record in records:
        try:
            _process_single_record(record, conn)
        except Exception as e:
            logger.error(f"Error processing record: {record}", exc_info=True)
            failed_results.append(record)
    
    conn.close()

    return {
        "batchItemFailures": [{"itemIdentifier": record["messageId"]} for record in failed_results] 
    }
def _process_single_record(record, pgdb):
    ctx = AgentContext(record, pgdb)
    return PIPELINE(ctx)
    
            



