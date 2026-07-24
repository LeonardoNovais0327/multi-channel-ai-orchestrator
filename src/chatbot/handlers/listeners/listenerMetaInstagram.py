from src.shared.db.repositories.user import UserRepository
from src.shared.db.repositories.instance import InstanceRepository
from src.shared.db.repositories.channel import ChannelRepository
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

from src.shared.db.repositories.identity import IdentityRepository
from src.chatbot.services.channels.instagram.instagram_provider import InstagramProvider
from src.chatbot.services.channels.instagram.types import (
    MetaInstagramWebhookPayload,
    MetaInstagramEntry,
    InstagramMessagingItem,
    InstagramMessageType,
    InstagramReferral,
    InstagramReaction,
    InstagramPostback,
    InstagramRead,
    MetaWebhookSenderRecipient,
)

logger = Logger(service="listenerMetaInstagram")

def get_handler(event, context):
    return asyncio.run(_get_handler(event))

async def _get_handler(event):
    queryString = event.get("queryStringParameters", {})
    if not queryString:
        return {"statusCode": 400, "body": "Missing query string"}
    
    challenge = queryString.get("hub.challenge")
    mode = queryString.get("hub.mode")
    verify_token = queryString.get("hub.verify_token")

    try:
        pgdb = await get_connection()
        channel_repo = ChannelRepository(pgdb)
        instance = await channel_repo.validate_by_meta_token(verify_token)
        if not instance:
            return {"statusCode": 404, "body": "Instance not found"}
    
    finally:
        await pgdb.close()

    if mode != "subscribe":
        return {"statusCode": 400, "body": "Invalid mode"}

    return {
        "statusCode": 200,
        "body": challenge
    }

def post_handler(event, context): 
    body = event.get("body")
    if not body:
        return {"statusCode": 400, "body": "Missing body"}

    try:
        payload: MetaInstagramWebhookPayload = json.loads(body) if isinstance(body, str) else body
    except json.JSONDecodeError:
        return {"statusCode": 400, "body": "Invalid JSON"}

    logger.info({"Payload": payload, "Type": type(payload)})

    if payload.get("object") != "instagram":
        return {"statusCode": 400, "body": "Invalid payload"}

    entries: list[MetaInstagramEntry] = payload.get("entry", [])
    for entry in entries:
        messaging_items: list[InstagramMessagingItem] = entry.get("messaging", [])
        for change in messaging_items:
            asyncio.run(_process_and_broadcast(change))

    return {"statusCode": 200}

async def _process_and_broadcast(change: InstagramMessagingItem):
    pgdb = await get_connection()

    read: InstagramRead | None = change.get("read")
    message: InstagramMessageType | None = change.get("message")
    recipient: MetaWebhookSenderRecipient | None = change.get("recipient")
    sender: MetaWebhookSenderRecipient | None = change.get("sender")
    referral: InstagramReferral | None = change.get("referral")

    is_attendant = bool(message.get("is_echo")) if message else False
    sender_id = sender.get("id", "") if sender else ""
    recipient_id = recipient.get("id", "") if recipient else ""

    channel_repo = ChannelRepository(pgdb)
    channels = await channel_repo.find_by_instagram_user_id(str(sender_id) if is_attendant else str(recipient_id))
    
    if not channels:
        logger.warn({
            "msg": "Message from unknown Instagram Account",
            "accountId": recipient_id
        })
        return

    channel = channels[0]
    # TODO add logic for echo / attendant message

    attachments = message.get("attachments") if message else None
    reply_to = message.get("reply_to") if message else None

    if (
        not message 
        or is_attendant 
        or (attachments and len(attachments) > 0 and attachments[0].get("type") == "story_mention") 
        or (reply_to and "story" in reply_to)
    ):
        logger.info({
            "msg": "Ignoring non-message event",
        })
        return
    
    # messages = InstagramProvider.mapInstagramMessageToDefaultMessage(change, channel.credentials)
    messages = InstagramProvider.mapInstagramMessageToDefaultMessage(change)
    if len(messages) > 0:
        try:
            for msg in messages:
                personIdentifier = msg.origin
                id_repo = IdentityRepository(pgdb)
                user = await id_repo.get_or_create_identity(
                    channel_id=channel.id, 
                    company_id=channel.company_id, 
                    external_identifier=personIdentifier
                    )
                
                if not user.name:
                    userData = await InstagramProvider.getInstaUserData(sender_id, channel.credentials)
                    await pgdb.execute(
                        """
                            Update contacts
                            SET name  = COALESCE($1, $2),
                                props = props || jsonb_build_object('username', $2)
                            WHERE id = $3
                        """, 
                        userData["name"], userData["username"], user.id
                        )

                message_receiver_repo = MessageReceiverRepository(pgdb)
                data = await message_receiver_repo.ingress_logic_instagram(external_identifier=personIdentifier, channel=channel)
                if not data:
                    logger.error({"msg": "Instance not found", "instance_id": msg["to"]})
                    return

                logger.info({
                    "Data fetched": "Success",
                    "Channel": str(data.channel.id), 
                    "Instance": str(data.instance.id), 
                    "Contact": str(data.user_id),
                    "Chat": str(data.chat_id)
                })
                message_repo = MessageRepository(pgdb)
                message_obj = await message_repo.save_message(data.chat_id, msg)
                event_envelope = {
                    "event_type": "message.received",
                    "context": {
                        "channel_id": str(data.channel.id),
                        "instance_id": str(data.instance.id),
                        "chat_id": str(data.chat_id),
                        "user_id": str(data.user_id)
                    },
                    "message": map_message(message_obj) # Sua mensagem mapeada idêntica a antes
                }
                broadcast_message(event_envelope)

        finally:
            await pgdb.close()


    # original_person_identifier = InstagramProvider.format_identifier(str(payload["from"]).split("/")[0])
    # is_attendant = "@desk.msging.net" in str(payload["from"])
    # person_identifier = original_person_identifier

    # if is_attendant:
    #     from urllib.parse import unquote
    #     person_identifier = unquote(original_person_identifier.split("@")[0])

    # message = {
    #     "id": str(uuid.uuid4()),
    #     "from": str(payload["from"]),
    #     "to": str(payload["to"]),
    #     "type": str(payload["type"]),
    #     "content": str(payload["content"]),
    #     "actor": "user" if not is_attendant else "assistant",
    #     "metadata": {
    #         # This instance_id means identifier not the actual id
    #         "instance_id": str(payload.get("metadata", {}).get("instance_id")),
    #         "name": str(payload.get("metadata", {}).get("name")),
    #         "phone_number": str(payload.get("metadata", {}).get("phone_number")),
    #         "#tunnel_originator": str(payload.get("metadata", {}).get("#tunnel_originator"))
    #     },
    # }
    # original_identifier = message.get("metadata", {}).get("#tunnel_originator")

    # logger.info({"msg": "Broadcasting websocket message", "message_id": message["id"]})
    
    # try:
    #     message_receiver_repo = MessageReceiverRepository(pgdb)
    #     data = await message_receiver_repo.ingress_logic(
    #         user_external_identifier=message["from"],
    #         original_identifier=original_identifier,
    #         instance_external_identifier=message["metadata"].get("instance_id")
    #     )
    #     if not data:
    #         logger.error({"msg": "Instance not found", "instance_id": message["to"]})
    #         return

    #     logger.info({
    #         "Data fetched": "Success",
    #         "Channel": str(data.channel.id), 
    #         "Instance": str(data.instance.id), 
    #         "Contact": str(data.user_id),
    #         "Chat": str(data.chat_id)
    #     })
    #     message_repo = MessageRepository(pgdb)
    #     message_obj = await message_repo.save_message_from_dict(data.chat_id, message)
    #     broadcast_message(map_message(message_obj))

    # finally:
    #     await pgdb.close()

    
