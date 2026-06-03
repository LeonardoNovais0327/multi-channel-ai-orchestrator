from src.shared.models import Instance, Chat, User, Message

from src.core.models.core_messages import CoreMessage, CoreSystemMessage

from src.core.services.prompt_service import convert_chat_messages_to_core_ai

async def build_chat_messages(
    instance: Instance,
    chat: Chat,
    user: User,
    messages: list[Message],
) -> list[CoreMessage]:
    # system_messages = build_system_messages(instance)
    # chat_messages = convert_chat_messages_to_core_ai(messages)

    # return system_messages + chat_messages
    return convert_chat_messages_to_core_ai(messages)

