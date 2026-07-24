import uuid
import json
import asyncio
# pyrefly: ignore [missing-import]
from aws_lambda_powertools import Logger

from src.core.models.agent_context import AgentContext
from src.shared.db.repositories.message import MessageRepository
from src.shared.models.message import Message, LLMRole, MessageMetadata
from src.core.services.sns_publisher import broadcast_message
from src.chatbot.services.channels.get_provider import get_provider

logger = Logger()


async def middleware(ctx: AgentContext, next_step: callable):
    logger.append_keys(request_id=ctx.raw_record.get("messageId"))
    logger.info({"m100-msg": "100-Message send and save reply started"})

    if not ctx.completion:
        raise ValueError("Chat completion not found in context")

    if not ctx.replyMessage:
        raise ValueError("Reply message not found in context")

    await send_assistant_messages_from_string(
        pgdb=ctx.pgdb,
        instance=ctx.instance,
        message=ctx.replyMessage,
        instance_messaging_id=ctx.botMessagingId,
        user_identifier=ctx.userIdentifier,
        chat_id=ctx.chat.id,
        channel=ctx.channel,
        completion=ctx.completion
    )

    # Telemetry client logic if needed (placeholder)
    # if ctx.message:
    #     logger.info({
    #         "msg": "chat reply sent telemetry captured",
    #         "message_id": ctx.message.id,
    #         "reply": ctx.replyMessage
    #     })

    return await next_step(ctx)


async def send_assistant_messages_from_string(
    pgdb,
    instance,
    channel,
    message: str,
    instance_messaging_id: str,
    user_identifier: str,
    chat_id: str,
    completion
):
    message_repo = MessageRepository(pgdb)
    # Split messages by double newlines and filter out empty ones
    message_parts = [part.strip() for part in message.split("\n\n") if part.strip()]

    # Fetch provider instance
    provider_fn = get_provider(pgdb)
    provider = await provider_fn(instance, user_identifier, channel)

    for index, content in enumerate(message_parts):
        try:
            # if index > 0:
            #     logger.info(f"Sending typing status to user: {user_identifier}")
            #     # await provider.send_typing_status(user_identifier) TODO: Typing status
            #     await asyncio.sleep(1.5)

            # Construct message metadata
            # Map LiteLLM/OpenAI usage/response information if available
            metadata_dict = {}
            if completion:
                metadata_dict["openai"] = {
                    "usage": getattr(completion, "usage", None),
                    "response": getattr(completion, "response", None)
                }

            message_obj = Message(
                id=str(uuid.uuid4()),
                origin=instance_messaging_id,
                destiny=user_identifier,
                actor=LLMRole.assistant,
                content=content,
                type="text/plain",
                metadata=MessageMetadata(**metadata_dict)
            )

            # Save the message to database
            await message_repo.save_message(chat_id, message_obj)

            # Send message via active provider
            await provider.send_message({
                "id": message_obj.id,
                "to": message_obj.destiny,
                "content": message_obj.content,
                "type": message_obj.type
            })

            # Broadcast message over SNS topic so that active websocket clients get notified
            # try:
            #     broadcast_message(message_obj)
            # except Exception as sns_error:
            #     logger.error({
            #         "msg": "Error broadcasting system message to SNS",
            #         "error": sns_error
            #     })

        except Exception as error:
            logger.error({
                "msg": "Error sending or saving chat reply",
                "error": error
            })
            raise error