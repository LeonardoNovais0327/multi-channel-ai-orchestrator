
from src.chatbot.services.channels.types import SendMessageType
from src.chatbot.services.channels.types import MessageChannel
from src.chatbot.services.channels.types import IBaseProvider
from src.chatbot.services.channels.instagram.types import InstagramMessagingItem
import os
import json
# pyrefly: ignore [missing-import]
import aiohttp
# pyrefly: ignore [missing-import]
from aws_lambda_powertools import Logger
import uuid
from src.shared.models import Instance, Message, LLMRole, Channel
from src.shared.models.message import MessageMetadata

from src.shared.models.channel import ChannelCredentials

import re

def remove_all_asterisks(text: str) -> str:
    return text.replace("*", "")

def replace_markdown_links_to_url(text: str) -> str:
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\2", text)

logger = Logger();

class InstagramProvider(IBaseProvider):
    def __init__(self, pgdb, instance: Instance = None, channel: Channel = None):
        self.pgdb = pgdb
        self.instance = instance
        self.channel = channel
        
        # The base URL of the websocket-chat relay server running locally or on serverless host
        self.base_url = os.getenv("META_INSTAGRAM_RELAY_URL", "https://graph.facebook.com/v20.0")

    @staticmethod
    def format_identifier(identifier: str) -> str:
        if identifier.endswith(MessageChannel.INSTAGRAM):
            return identifier
        return f"{identifier}@{MessageChannel.INSTAGRAM}"

    async def send_message(self, options: SendMessageType) -> any:
        msg_id = options.get("id")
        to = options.get("to", "")
        content = options.get("content")
        msg_type = options.get("type", "text/plain")

        message_content = content
        if isinstance(content, str):
            message_content = remove_all_asterisks(message_content)
            message_content = replace_markdown_links_to_url(message_content)

        recipient_id = to.split("@")[0] if "@" in to else to

        if msg_type == "text/plain":
            message_payload = {"text": message_content}
        elif msg_type == "application/vnd.lime.media-link+json":
            if isinstance(message_content, str):
                message_payload = {"text": message_content}
            elif isinstance(message_content, dict):
                content_type = message_content.get("type", "")
                media_kind = content_type.split("/")[0] if "/" in content_type else "image"
                message_payload = {
                    "attachment": {
                        "type": media_kind,
                        "payload": {
                            "url": message_content.get("uri") or message_content.get("url")
                        }
                    }
                }
            else:
                message_payload = {"text": str(message_content)}
        else:
            message_payload = {"text": message_content if isinstance(message_content, str) else json.dumps(message_content)}

        payload = {
            "recipient": {"id": recipient_id},
            "message": message_payload
        }

        credentials_id = getattr(self.channel.credentials, "pageId", None)
        url = f"{self.base_url}/{credentials_id}/messages"

        headers = {}
        access_token = getattr(self.channel.credentials, "access_token", None)
        if access_token:
            headers["Authorization"] = f"Bearer {access_token}"

        data_bytes = json.dumps(payload, ensure_ascii=True).encode('utf-8')
        cleaned_headers = {
            "Authorization": headers.get("Authorization", "").strip(),
            "Content-Type": "application/json; charset=utf-8",
            "Content-Length": str(len(data_bytes))
        }

        logger.info({"url": url, "payload": payload, "headers": cleaned_headers})
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, data=data_bytes, headers=cleaned_headers) as response:
                    if response.status not in (200, 201):
                        resp_text = await response.text()
                        logger.error(f"Meta Instagram returned status {response.status}: {resp_text}")
                        return {"status": "error", "code": response.status}
                    
                    data = await response.json()

                    if msg_id and data:
                        q_update = """
                            UPDATE messages
                            SET metadata = jsonb_set(metadata, '{#ig}', $1::jsonb)
                            WHERE id = $2::uuid
                        """
                        await self.pgdb.execute(q_update, json.dumps(data), msg_id)

                    return data
        except Exception as e:
            logger.error(f"Failed to send reply message to meta Instagram: {e}")
            raise e

    async def send_typing_status(self, to: str) -> None:
        logger.info("Typing status not yet implemented for Meta Instagram")

    @staticmethod
    def mapInstagramMessageToDefaultMessage(change: InstagramMessagingItem) -> list[Message]:
        sender = change.get("sender") or {}
        recipient = change.get("recipient") or {}
        message_dict = change.get("message")
        postback_dict = change.get("postback")

        sender_id = sender.get("id", "")
        recipient_id = recipient.get("id", "")

        origin = InstagramProvider.format_identifier(sender_id)
        destiny = InstagramProvider.format_identifier(recipient_id)

        messages: list[Message] = []

        if message_dict:
            is_echo = bool(message_dict.get("is_echo"))
            mid = message_dict.get("mid") or str(uuid.uuid4())
            text = message_dict.get("text")
            
            content = text or ""
            msg_type = "text/plain"

            attachments = message_dict.get("attachments")
            if not content and attachments and len(attachments) > 0:
                first_attachment = attachments[0]
                content = first_attachment.get("payload", {}).get("url", "")
                msg_type = first_attachment.get("type", "text/plain")

            msg = Message(
                id=mid,
                origin=origin,
                destiny=destiny,
                type=msg_type,
                content=content,
                metadata=MessageMetadata(
                    unique_id=mid,
                    tunnel_originator=origin
                ),
                actor=LLMRole.assistant if is_echo else LLMRole.user,
            )
            messages.append(msg)

        elif postback_dict:
            mid = postback_dict.get("mid") or str(uuid.uuid4())
            payload_str = postback_dict.get("payload") or postback_dict.get("title") or ""
            
            msg = Message(
                id=mid,
                origin=origin,
                destiny=destiny,
                type="text/plain",
                content=payload_str,
                metadata=MessageMetadata(
                    unique_id=mid,
                    tunnel_originator=origin
                ),
                actor=LLMRole.user,
            )
            messages.append(msg)

        return messages

    @staticmethod
    async def getInstaUserData(user_id: str, credentials: ChannelCredentials):
        url = f"https://graph.facebook.com/v20.0/{user_id}"
        access_token = getattr(credentials, "access_token", None)
        headers = {}
        if access_token:
            headers["Authorization"] = f"Bearer {access_token}"

        cleaned_headers = {
            "Authorization": headers.get("Authorization", "").strip(),
        }
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=cleaned_headers) as response:
                if response.status not in (200, 201):
                    resp_text = await response.text()
                    logger.error(f"Meta Instagram returned status {response.status}: {resp_text}")
                    return {"status": "error", "code": response.status}
                
                data = await response.json()
                return data

        
        