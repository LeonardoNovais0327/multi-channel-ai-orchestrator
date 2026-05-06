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
    required = ["from", "to", "content", "type"]
    missing = [f for f in required if not payload.get(f)]
    if missing:
        return {"statusCode": 400, "body": f"Missing fields: {', '.join(missing)}"}

    
    # logger.info({"msg": "Listener websocket", "event": event})
    asyncio.run(_process_and_broadcast(payload))

    return {"statusCode": 200}


async def _process_and_broadcast(payload: dict):
    pgdb = await get_connection()

    # logger.info({"msg": "Listener websocket", "payload": payload})

    original_person_identifier = str(payload["from"]).split("/")[0]
    is_attendant = "@desk.msging.net" in original_person_identifier
    person_identifier = original_person_identifier

    if is_attendant:
        from urllib.parse import unquote
        person_identifier = unquote(original_person_identifier.split("@")[0])

    message = {
        "id": str(uuid.uuid4()),
        "from": str(payload["from"]),
        "to": str(payload["to"]),
        "type": str(payload["type"]),
        "content": str(payload["content"]),
        "role": "user" if not is_attendant else "assistant",
        "metadata": {
            "instance_id": str(payload.get("metadata", {}).get("instance_id")),
            "channel": str(payload.get("metadata", {}).get("channel")),
            "name": str(payload.get("metadata", {}).get("name")),
            "phone_number": str(payload.get("metadata", {}).get("phone_number")),
        },
    }
    original_identifier = message.get("metadata", {}).get("#tunnel.originator") or person_identifier

    logger.info({"msg": "Broadcasting websocket message", "message_id": message["id"]})
    # logger.info({"msg": "Broadcasting websocket message", "REMOVE - Message": message, "REMOVE - Payload": payload, "REMOVE - InstanceId": payload["instance_id"], "REMOVE - Phone": payload["phone_number"], "REMOVE - Name": payload["name"], "REMOVE - Type": payload["type"]})
    
    try:
        # Update message actor if attendant
        if is_attendant:
            message["role"] = "assistant"

        # 1. Find instance
        instance_repo = InstanceRepository(pgdb)
        instance = await instance_repo.get_instance_for_contact(
            bot_id=message["metadata"].get("instance_id"),
            contact_id=original_identifier,
            should_skip_phone=True,
        )
        if not instance:
            logger.error({"msg": "Instance not found", "instance_id": message["to"]})
            return

        # 2. Find or create person
        user_repo = UserRepository(pgdb)
        user = await user_repo.find_or_create_user(
            identifier=person_identifier,
            company_id=instance.company_id,
            original_identifier=original_identifier,
            extras={"name": message["metadata"].get("name"), "phoneNumber": message["metadata"].get("phoneNumber")},
        )

        # 3. Find or create open chat
        chat_repo = ChatRepository(pgdb)
        chat = await chat_repo.find_or_create_chat(
            contact_id=user.id,
            instance_id=instance.id,
        )

        # 4. Save message to DB
        message_repo = MessageRepository(pgdb)
        await message_repo.save_message(chat.id, message)

        # 5. Broadcast to SNS → SQS → messageProcessor pipelin
        from src.shared.db.mappers import map_message
        msg_obj = map_message(message)
        broadcast_message(msg_obj)

    finally:
        await pgdb.close()
