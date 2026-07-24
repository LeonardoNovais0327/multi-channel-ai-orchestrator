from typing import TypedDict, Union, Dict, Any, Optional, Protocol, runtime_checkable
from enum import StrEnum


class MessageChannel(StrEnum):
    CHAT = "chat.channel.novais"
    # WHATSAPP = "whatsapp.channel.novais"
    INSTAGRAM = "instagram.channel.novais"
    # BOTMAKER = "botmaker.channel.novais"


class SendMessageType(TypedDict):
    id: str
    to: str
    content: Union[str, Dict[str, Any]]
    type: Optional[str]


@runtime_checkable
class IBaseProvider(Protocol):
    credentials_id: str

    @staticmethod
    def format_identifier(identifier: str) -> str:
        ...

    async def send_message(self, options: SendMessageType) -> Any:
        ...

    async def send_typing_status(self, to: str) -> None:
        ...
