import os
import json
# pyrefly: ignore [missing-import]
import aiohttp
# pyrefly: ignore [missing-import]
from aws_lambda_powertools import Logger
from src.shared.models import Instance

from src.chatbot.services.channels.types import IBaseProvider, SendMessageType, MessageChannel


logger = Logger();

class InstagramProvider(IBaseProvider):
    def __init__(self, pgdb, instance: Instance):
        self.pgdb = pgdb
        self.instance = instance

        # Extract chat credentials ID from instance props
        instagram_props = getattr(instance.props, "meta", {}) or {}
        if isinstance(instagram_props, dict):
            self.credentials_id = instagram_props.get("id", "default_chat_id")
        else:
            self.credentials_id = getattr(instagram_props, "id", "default_chat_id")

        # The base URL of the websocket-chat relay server running locally or on serverless host
        self.base_url = os.getenv("META_INSTAGRAM_RELAY_URL", "https://graph.instagram.com/v20.0")

    def format_identifier(self, identifier: str) -> str:
        if identifier.endswith(MessageChannel.INSTAGRAM):
            return identifier
        return f"{identifier}@{MessageChannel.INSTAGRAM}"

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
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    if response.status not in (200, 201):
                        resp_text = await response.text()
                        logger.error(f"Meta Instagram returned status {response.status}: {resp_text}")
                        return {"status": "error", "code": response.status}
                    return await response.json()
        except Exception as e:
            logger.error(f"Failed to send reply message to meta Instagram: {e}")
            raise e

    async def send_typing_status(self, to: str) -> None:
        # to_id = to.split("@")[0] if "@" in to else to
        # payload = {
        #     "client_id": to_id,
        #     "type": "typing",
        #     "state": "composing"
        # }
        # url = f"{self.base_url}/reply"
        # logger.info(f"Sending typing status to meta Instagram: {url}")
        # try:
        #     async with aiohttp.ClientSession() as session:
        #         async with session.post(url, json=payload) as response:
        #             pass
        # except Exception as e:
        #     logger.error(f"Failed to send typing status to relay server: {e}")
        logger.info("Typing status not yet implemented for Meta Instagram")

    def parseInstagramPayloadToDefaultPayload(self, payload: object):
        pass