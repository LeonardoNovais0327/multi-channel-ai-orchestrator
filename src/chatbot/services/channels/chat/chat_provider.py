import os
import json
# pyrefly: ignore [missing-import]
import aiohttp
# pyrefly: ignore [missing-import]
from aws_lambda_powertools import Logger

from src.shared.models.instance import Instance
from src.chatbot.services.channels.types import IBaseProvider, SendMessageType, MessageChannel

logger = Logger()


from typing import Optional
from src.shared.models import Channel

class ChatProvider(IBaseProvider):
    def __init__(self, pgdb, instance: Instance, channel: Optional[Channel] = None):
        self.pgdb = pgdb
        self.instance = instance
        self.channel = channel

        # Extract chat credentials ID from instance props
        chat_props = getattr(instance.props, "chat", {}) or {}
        if isinstance(chat_props, dict):
            self.credentials_id = chat_props.get("id", "default_chat_id")
        else:
            self.credentials_id = getattr(chat_props, "id", "default_chat_id")

        # The base URL of the websocket-chat relay server running locally or on serverless host
        self.base_url = os.getenv("WEBSOCKET_CHAT_RELAY_URL", "http://localhost:8080")

    @staticmethod
    def format_identifier(identifier: str) -> str:
        if identifier.endswith(MessageChannel.CHAT):
            return identifier
        return f"{identifier}@{MessageChannel.CHAT}"

    async def send_message(self, options: SendMessageType) -> any:
        to_id = options.get("to")
        # Extract phone number from identifier (e.g. "+5511999999999@msging.net" -> "+5511999999999")
        client_id = to_id.split("@")[0] if "@" in to_id else to_id

        content = options.get("content")
        message_text = content if isinstance(content, str) else json.dumps(content)

        payload = {
            "client_id": client_id,
            "message": message_text,
            "type": "message"
        }

        url = f"{self.base_url}/reply"
        # logger.info(f"Sending reply to websocket relay server: {url} with payload {payload}")

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    if response.status not in (200, 201):
                        resp_text = await response.text()
                        logger.error(f"Relay server returned status {response.status}: {resp_text}")
                        return {"status": "error", "code": response.status}
                    return await response.json()
        except Exception as e:
            logger.error(f"Failed to send reply message to relay server: {e}")
            raise e

    async def send_typing_status(self, to: str) -> None:
        to_id = to.split("@")[0] if "@" in to else to
        payload = {
            "client_id": to_id,
            "type": "typing",
            "state": "composing"
        }
        url = f"{self.base_url}/reply"
        logger.info(f"Sending typing status to websocket relay: {url}")
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    pass
        except Exception as e:
            logger.error(f"Failed to send typing status to relay server: {e}")
