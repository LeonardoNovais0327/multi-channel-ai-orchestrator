import json
import uuid
import asyncio
from aws_lambda_powertools import Logger
from src.shared.services.sns_publisher import broadcast_message
from src.shared.db.db_client import get_connection
from src.shared.db.repositories.instance import InstanceRepository
from src.shared.db.repositories.user import UserRepository
from src.shared.db.repositories.chat import ChatRepository
from src.shared.db.repositories.message import MessageRepository

logger = Logger(service="listenerWebsocket")


def handler(event, context): 
    body = event.get("body")
    if not body:
        return {"statusCode": 400, "body": "Missing body"}

    try:
        payload = json.loads(body) if isinstance(body, str) else body
    except json.JSONDecodeError:
        return {"statusCode": 400, "body": "Invalid JSON"}

    # Validate required fields
    required = ["instance_id", "phone_number", "content", "type"]
    missing = [f for f in required if not payload.get(f)]
    if missing:
        return {"statusCode": 400, "body": f"Missing fields: {', '.join(missing)}"}

    message = {
        "id": str(uuid.uuid4()),
        "from": payload["phone_number"],
        "to": payload["instance_id"],
        "type": payload["type"],
        "content": payload["content"],
        "actor": "user",
        "metadata": {
            "channel": "websocket",
            "name": payload.get("name"),
        },
    }

    logger.info({"msg": "Broadcasting websocket message", "message_id": message["id"]})
    asyncio.run(_process_and_broadcast(message, payload))

    return {"statusCode": 200}


async def _process_and_broadcast(message: dict, payload: dict):
    pgdb = await get_connection()
    try:
        # 0. Resolve person identifier
        original_person_identifier = message["from"].split("/")[0]
        is_attendant = "@desk.msging.net" in original_person_identifier
        person_identifier = original_person_identifier

        if is_attendant:
            from urllib.parse import unquote
            person_identifier = unquote(original_person_identifier.split("@")[0])

        original_identifier = message.get("metadata", {}).get("#tunnel.originator") or person_identifier

        # Update message actor if attendant
        if is_attendant:
            message["actor"] = "assistant"

        # 1. Find instance
        instance_repo = InstanceRepository(pgdb)
        instance = await instance_repo.get_instance_for_contact(
            bot_id=payload["instance_id"],
            contact_id=original_identifier,
            should_skip_phone=True,
        )
        if not instance:
            logger.error({"msg": "Instance not found", "instance_id": payload["instance_id"]})
            return

        # 2. Find or create person
        user_repo = UserRepository(pgdb)
        user = await user_repo.find_or_create_user(
            identifier=person_identifier,
            partner_id=instance.partner_id,
            original_identifier=original_identifier,
            extras={"name": payload.get("name"), "phoneNumber": payload["phone_number"]},
        )

        # 3. Find or create open chat
        chat_repo = ChatRepository(pgdb)
        chat = await chat_repo.find_or_create_chat(
            user_id=user.id,
            instance_id=instance.id,
        )

        # 4. Save message to DB
        message_repo = MessageRepository(pgdb)
        await message_repo.save_message(chat.id, message)

        # 5. Broadcast to SNS → SQS → messageProcessor pipeline
        broadcast_message(message)

    finally:
        await pgdb.close()
