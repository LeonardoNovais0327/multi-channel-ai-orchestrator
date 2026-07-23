from src.chatbot.services.channels.meta.instagram_provider import InstagramProvider
import json
import uuid
import asyncio
# pyrefly: ignore [missing-import]
from aws_lambda_powertools import Logger
from src.core.services.sns_publisher import broadcast_message
from src.shared.db.db_client import get_connection
from src.shared.db.repositories.message import MessageRepository
from src.shared.db.repositories.message_receiver import MessageReceiverRepository
from src.shared.db.mappers import map_message

logger = Logger(service="listenerWebsocket")


def handler(event, context): 
    body = event.get("body")
    if not body:
        return {"statusCode": 400, "body": "Missing body"}

    try:
        payload = json.loads(body) if isinstance(body, str) else body
        payload = InstagramProvider.parseInstagramPayloadToDefaultPayload(payload)
    except json.JSONDecodeError:
        return {"statusCode": 400, "body": "Invalid JSON"}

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

    original_person_identifier = InstagramProvider.format_identifier(str(payload["from"]).split("/")[0])
    is_attendant = "@desk.msging.net" in str(payload["from"])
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
        "actor": "user" if not is_attendant else "assistant",
        "metadata": {
            # This instance_id means identifier not the actual id
            "instance_id": str(payload.get("metadata", {}).get("instance_id")),
            "name": str(payload.get("metadata", {}).get("name")),
            "phone_number": str(payload.get("metadata", {}).get("phone_number")),
            "#tunnel_originator": str(payload.get("metadata", {}).get("#tunnel_originator"))
        },
    }
    original_identifier = message.get("metadata", {}).get("#tunnel_originator")

    logger.info({"msg": "Broadcasting websocket message", "message_id": message["id"]})
    
    try:
        message_receiver_repo = MessageReceiverRepository(pgdb)
        data = await message_receiver_repo.ingress_logic(
            user_external_identifier=message["from"],
            original_identifier=original_identifier,
            instance_external_identifier=message["metadata"].get("instance_id")
        )
        if not data:
            logger.error({"msg": "Instance not found", "instance_id": message["to"]})
            return

        logger.info({
            "Data fetched": "Success",
            "Channel": str(data.channel.id), 
            "Instance": str(data.instance.id), 
            "Contact": str(data.user_id),
            "Chat": str(data.chat_id)
        })
        message_repo = MessageRepository(pgdb)
        message_obj = await message_repo.save_message_from_dict(data.chat_id, message)
        broadcast_message(map_message(message_obj))

    finally:
        await pgdb.close()

    return {"statusCode": 200}
