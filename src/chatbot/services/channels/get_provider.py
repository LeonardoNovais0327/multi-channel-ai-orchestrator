from src.chatbot.services.channels.types import MessageChannel
from typing import Optional, Dict, Type

from src.shared.models import Instance, Channel
from src.chatbot.services.channels.types import IBaseProvider
from src.chatbot.services.channels.chat.chat_provider import ChatProvider
from src.chatbot.services.channels.instagram.instagram_provider import InstagramProvider

def get_provider(pgdb):
    _registry: Dict[str, Type[IBaseProvider]] = {
        MessageChannel.CHAT : ChatProvider,
        MessageChannel.INSTAGRAM : InstagramProvider,  # Registro limpo e isolado
    }

    async def _get(instance: Instance, person_identifier: Optional[str] = None, channel: Optional[Channel] = None):
        if person_identifier and "@" in person_identifier:
            provider_name = person_identifier.split("@")[1]
        else:
            provider_name = ""
        
        provider_class = _registry.get(provider_name.lower())
        if not provider_class:
            raise ValueError(f"Provider '{provider_name}' não está registrado ou não é suportado.")
        
        # Instancia passando as credenciais que o m100 vai usar para buscar os tokens
        return provider_class(pgdb, instance, channel)
    return _get
