import json
# pyrefly: ignore [missing-import]
from aws_lambda_powertools import Logger

logger = Logger(service="health")


def handler(event, context):
    logger.info({"msg": "Health check requested"})
    return {
        "statusCode": 200,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": json.dumps({"status": "ok", "service": "project-m-chatbot"})
    }
