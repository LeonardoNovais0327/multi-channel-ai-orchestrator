import re
# pyrefly: ignore [missing-import]
from aws_lambda_powertools import Logger

from src.core.models.agent_context import AgentContext
# from src.core.agents.factory import AgentFactory
from src.core.models.core_messages import CoreSystemMessage, CoreAssistantMessage
from src.shared.models.message import LLMRole

logger = Logger()


def has_image_link(text: str) -> bool:
    if not text:
        return False
    # Simple regex to check for image extensions in markdown or URLs
    image_regex = r"(https?://\S+\.(?:png|jpe?g|gif|webp|bmp|svg)(?:\?\S+)?)"
    return bool(re.search(image_regex, text, re.IGNORECASE))


async def middleware(ctx: AgentContext, next_step: callable):
    logger.append_keys(request_id=ctx.raw_record.get("messageId"))
    logger.info({"m92-msg": "92-Message chat message validation started"})

    if not ctx.completion or not ctx.chat or not ctx.instance or not ctx.chat_messages:
        raise ValueError("Missing required context variables")

    # logger.info({"msg": "Chat completion", "data": ctx.completion, "type": type(ctx.completion)})
    response = getattr(ctx.completion, "content", None)
    ctx.replyMessage = response

    if not ctx.replyMessage:
        raise ValueError("No message found in chat completion")

    try:
        # if has_image_link(ctx.replyMessage):
        #     logger.info({"msg": "Image link detected in reply, generating new completion without links"})
        #     agent = await AgentFactory.create_agent(ctx)
            
        #     validation_messages = list(ctx.chat_messages)
        #     validation_messages.append(
        #         CoreSystemMessage(
        #             role=LLMRole.system,
        #             content="Never ever send links. Focus on the positive aspects and benefits of the place. Avoid expressing regret or apologies."
        #         )
        #     )

        #     data = await agent.ai.get_messages_completion(
        #         tools=agent.enabled_tools,
        #         memory=validation_messages
        #     )

        #     if getattr(data, "content", None):
        #         ctx.replyMessage = data.content

        # Handle disable emoji logic if set in instance props
        disable_emoji = False
        if ctx.instance and ctx.instance.props:
            props = ctx.instance.props
            disable_emoji = getattr(props, "disableEmoji", False) or (
                props.model_extra and props.model_extra.get("disableEmoji")
            )

        if disable_emoji:
            logger.info({"msg": "Emoji stripping enabled, removing emojis from reply"})
            # Regex covering common emoji ranges in unicode
            emoji_pattern = re.compile(
                r'[\u00a9\u00ae\u2000-\u3300]|[\U0001F000-\U0001FFFF]'
            )
            ctx.replyMessage = emoji_pattern.sub('', ctx.replyMessage).strip()

    except Exception as error:
        logger.error({
            "msg": "Error handling chat message validation",
            "error": error,
        })
        raise error

    return await next_step(ctx)
