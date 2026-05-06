from src.shared.models import Message
import boto3
import os
import logging

logger = logging.getLogger(__name__)


def broadcast_message(message: Message):
    """Publishes a formatted SNS notification to the configured topic."""
    client = boto3.client(
        "sns",
        endpoint_url=os.getenv("AWS_ENDPOINT_URL"),
        region_name=os.getenv("AWS_REGION", "us-east-1")
    )
    topic_arn = os.getenv("RECIEVE_MESSAGE_SNS_TOPIC_ARN")

    if not topic_arn:
        raise ValueError("SNS_TOPIC_ARN environment variable is not set")

    response = client.publish(
        TopicArn=topic_arn,
        Message=message.model_dump_json(by_alias=True),
        # MessageGroupId=message.metadata.unique_id or str(message.id),
    )
    logger.info({"msg": "SNS notification published", "message_id": response.get("MessageId")})
