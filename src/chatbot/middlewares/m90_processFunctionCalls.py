import json
import uuid
# pyrefly: ignore [missing-import]
from aws_lambda_powertools import Logger

from src.core.models.agent_context import AgentContext
from src.core.agents.factory import AgentFactory
from src.shared.db.repositories.message import MessageRepository
from src.shared.models.message import Message, LLMRole, MessageMetadata
from src.core.models.core_messages import CoreSystemMessage, CoreAssistantMessage, CoreToolMessage

logger = Logger()


async def middleware(ctx: AgentContext, next_step: callable):
    logger.append_keys(request_id=ctx.raw_record.get("messageId"))
    logger.info({"m90-msg": "90-Message process function calls started"})

    if (not ctx.completion
        or not ctx.chat_messages
        or not ctx.chat
        or not ctx.instance
        or not ctx.userIdentifier
        or not ctx.botMessagingId
    ):
        return await next_step(ctx)

    # Check if completion has any tool calls
    tool_calls = getattr(ctx.completion, "tool_calls", None)
    if not tool_calls:
        await ctx.agent.close_all_connections()
        return await next_step(ctx)

    message_repo = MessageRepository(ctx.pgdb)
    agent = ctx.agent
    if not agent:
        logger.error("Agent not found in context")
        raise ValueError("Agent not found in context")

    round_count = 0
    try:
        while True:
            completion = ctx.completion
            tool_calls = getattr(completion, "tool_calls", None)
            if not tool_calls:
                break

            logger.info({
                "msg": "Function call round",
                "round": round_count,
            })

            # Prevent infinite loops
            if round_count >= 5:
                logger.warning({
                    "msg": "Possible infinite loop detected",
                    # "chat_messages": ctx.chat_messages,
                })
                ctx.chat_messages.append(
                    CoreSystemMessage(
                        role="system",
                        content="Break the loop. Respond to the user with a message to avoid infinite loops."
                    )
                )
                
                # Call AI without tools to force response to user
                completion = await agent.run(with_tools=False)
                ctx.completion = completion
                if getattr(completion, "content", None):
                    ctx.chat_messages.append(
                        CoreAssistantMessage(
                            role="assistant",
                            content=completion.content,
                        )
                    )
                break

            round_count += 1

            # If completion has text content, save it to db
            if getattr(completion, "content", None):
                text_msg = Message(
                    id=str(uuid.uuid4()),
                    actor="assistant",
                    origin=ctx.botMessagingId,
                    destiny=ctx.userIdentifier,
                    type="text/plain",
                    content=completion.content,
                    metadata=MessageMetadata(
                        message_emitter=LLMRole.assistant
                    )
                )
                await message_repo.save_message(ctx.chat.id, text_msg)

            # Process the first tool call
            tool_call = tool_calls[0]
            
            # Helper to extract properties from LiteLLM / OpenAI tool call object
            if isinstance(tool_call, dict):
                tool_name = tool_call.get("function", {}).get("name")
                tool_args = tool_call.get("function", {}).get("arguments", {})
                tool_call_id = tool_call.get("id")
            else:
                tool_name = getattr(getattr(tool_call, "function", None), "name", None)
                tool_args = getattr(getattr(tool_call, "function", None), "arguments", {})
                tool_call_id = getattr(tool_call, "id", None)

            if isinstance(tool_args, str):
                try:
                    tool_args = json.loads(tool_args)
                except Exception:
                    pass

            # Save assistant message with tool calls to database
            tool_call_content = json.dumps({
                "name": tool_name,
                "arguments": tool_args,
            })
            assistant_tool_msg = Message(
                id=str(uuid.uuid4()),
                actor=LLMRole.assistant,
                origin=ctx.botMessagingId,
                destiny=ctx.userIdentifier,
                type="application/json",
                content=tool_call_content,
                metadata=MessageMetadata(
                    tool_call=tool_call_id
                )
            )
            await message_repo.save_message(ctx.chat.id, assistant_tool_msg)

            logger.info({
                "msg": "Executing tool call",
                "tool_name": tool_name,
                "args": tool_args,
            })

            # Execute the tool call
            try:
                result = await agent.mcp.call_tool(tool_name, tool_args)
            except Exception as e:
                logger.error(f"Error executing tool {tool_name}: {e}")
                result = f"Error: {str(e)}"
            
            if isinstance(result, dict):
                content_str = result.get("result") or result.get("text") or json.dumps(result)
            else:
                content_str = str(result)
            
            # logger.info({
            #     "event": "mcp_tool_result",
            #     "tool_name": tool_name,
            #     "args": tool_args,
            #     "result": content_str
            # })
            # Save tool result message to database
            tool_result_msg = Message(
                id=str(uuid.uuid4()),
                actor=LLMRole.tool,
                origin=ctx.botMessagingId,
                destiny=ctx.userIdentifier,
                type="text/plain",
                content=content_str,
                metadata=MessageMetadata(
                    tool_call=tool_call_id
                )
            )
            await message_repo.save_message(ctx.chat.id, tool_result_msg)

            # Format and append assistant tool call and tool result messages as CoreMessages
            assistant_core_msg = CoreAssistantMessage(
                role="assistant",
                content=[
                    {
                        "type": "tool-call",
                        "toolCallId": tool_call_id,
                        "toolName": tool_name,
                        "args": tool_args,
                    }
                ]
            )

            tool_core_msg = CoreToolMessage(
                role="tool",
                tool_call_id=tool_call_id,
                name=tool_name,
                content=content_str
            )

            ctx.chat_messages.extend([assistant_core_msg, tool_core_msg])

            # Call AI client again with updated chat messages
            completion = await agent.run()
            ctx.completion = completion

            # If completion has text response, append to memory history
            if getattr(completion, "content", None):
                ctx.chat_messages.append(
                    CoreAssistantMessage(
                        role="assistant",
                        content=completion.content,
                    )
                )

    except Exception as e:
        logger.error(f"Error handling function calls: {e}")
        raise e

    await ctx.agent.close_all_connections()
    return await next_step(ctx)
