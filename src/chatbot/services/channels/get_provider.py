from typing import Optional
from src.shared.models.instance import Instance
from src.chatbot.services.channels.chat.chat_provider import ChatProvider


def get_provider(pgdb):
    async def _get(instance: Instance, person_identifier: Optional[str] = None):
        # In the future, this factory will resolve other messaging channels (WhatsApp, Blip, etc.)
        # based on instance properties. For now, it defaults to the ChatProvider.
        return ChatProvider(pgdb, instance)
    return _get
