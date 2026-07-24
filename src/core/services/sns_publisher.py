import json
import os
import logging
import boto3
from pydantic import BaseModel

logger = logging.getLogger(__name__)


def _default_serializer(o):
    if isinstance(o, BaseModel):
        return o.model_dump(by_alias=True)
    return str(o)


def broadcast_message(event: dict):
    """Publishes a formatted SNS notification to the configured topic."""
    client = boto3.client(
        "sns",
        endpoint_url=os.getenv("AWS_ENDPOINT_URL"),
        region_name=os.getenv("AWS_REGION", "us-east-1")
    )
    topic_arn = os.getenv("RECIEVE_MESSAGE_SNS_TOPIC_ARN")

    if not topic_arn:
        raise ValueError("SNS_TOPIC_ARN environment variable is not set")

    payload_str = json.dumps(event, default=_default_serializer)

    response = client.publish(
        TopicArn=topic_arn,
        Message=payload_str,
    )
    logger.info({"msg": "SNS notification published", "message_id": response.get("MessageId")})
