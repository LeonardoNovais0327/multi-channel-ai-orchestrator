from src.shared.models.message import Message

from src.core.models.core_messages import CoreMessage

def convert_chat_messages_to_core_ai(messages: list[Message]) -> list[CoreMessage]:
    sorted_messages = sort_tool_calls(messages)
    merged_messages = merge_consecutive_messages(sorted_messages)

    core_ai_messages = list(map(convert_to_ai_messsage, merged_messages))
    core_ai_messages = assign_tool_call_id(core_ai_messages)
    core_ai_messages = move_tool_responses_after_tool_calls(core_ai_messages)

    return validate_and_insert_tool_responses(core_ai_messages)


def sort_tool_calls(messages: list[Message]) -> list[Message]:
    output: list[Message] = []
    last_index_map: dict[str, int] = {}

    for msg in messages:
        tool_call_id = None
        if msg.metadata:
            tool_call_id = getattr(msg.metadata, "tool_call_id", None)
            if tool_call_id is None and msg.metadata.model_extra:
                tool_call_id = msg.metadata.model_extra.get("tool_call_id")

        if tool_call_id:
            last_index = last_index_map.get(tool_call_id)
            if last_index is not None:
                output.insert(last_index + 1, msg)
                last_index_map[tool_call_id] = last_index + 1
                for id_key in last_index_map:
                    if id_key != tool_call_id and last_index_map[id_key] >= last_index + 1:
                        last_index_map[id_key] += 1
            else:
                output.append(msg)
                last_index_map[tool_call_id] = len(output) - 1
        else:
            output.append(msg)

    return output

def merge_consecutive_messages(messages: list[Message]) -> list[Message]:
    from src.shared.models.message import LLMRole
    import json

    acc: list[Message] = []
    tool_merge: list[str] = []

    for message in messages:
        if message.actor != LLMRole.tool:
            tool_merge.clear()

        if not acc:
            acc.append(message)
            continue

        previous_message = acc[-1]

        def get_message_emitter(msg: Message) -> str | None:
            if not msg.metadata:
                return None
            if msg.metadata.message_emitter is not None:
                return msg.metadata.message_emitter
            if msg.metadata.model_extra:
                return msg.metadata.model_extra.get("#messageEmitter") or msg.metadata.model_extra.get("message_emitter")
            return None

        if (previous_message.actor == message.actor
            and message.type == "text/plain"
            and previous_message.type == "text/plain"
            and get_message_emitter(message) == get_message_emitter(previous_message)
        ):
            previous_message.id = message.id
            previous_message.content += f"\n\n{message.content}"
            if previous_message.metadata and message.metadata:
                merged_data = previous_message.metadata.model_dump(by_alias=True)
                merged_data.update(message.metadata.model_dump(by_alias=True, exclude_unset=True))
                if previous_message.metadata.model_extra or message.metadata.model_extra:
                    extra = (previous_message.metadata.model_extra or {}).copy()
                    extra.update(message.metadata.model_extra or {})
                    merged_data.update(extra)
                previous_message.metadata = previous_message.metadata.__class__(**merged_data)
            elif message.metadata:
                previous_message.metadata = message.metadata
            continue

        if (previous_message.actor == LLMRole.tool
            and message.actor == LLMRole.tool
        ):
            if not tool_merge:
                tool_merge.append(previous_message.content)

            tool_merge.append(message.content)
            previous_message.content = json.dumps(tool_merge)
            continue

        acc.append(message)

    return acc

def convert_to_ai_messsage(message: Message) -> CoreMessage:
    from src.shared.models.message import LLMRole
    from src.core.models.core_messages import (
        CoreSystemMessage,
        CoreUserMessage,
        CoreAssistantMessage,
        CoreToolMessage
    )
    import json
    from typing import Any
    role = message.actor
    def get_metadata_field(field_name: str) -> Any:
        if not message.metadata:
            return None
        val = getattr(message.metadata, field_name, None)
        if val is None and message.metadata.model_extra:
            val = message.metadata.model_extra.get(field_name)
        return val
    tool_call_id = get_metadata_field("tool_call_id") or message.id
    function_name = get_metadata_field("function_name")
    if role == LLMRole.system:
        return CoreSystemMessage(
            role=LLMRole.system,
            content=message.content
        )
    elif role == LLMRole.user:
        return CoreUserMessage(
            role=LLMRole.user,
            content=message.content
        )
    elif role == LLMRole.assistant:
        if getattr(message, "type", None) == "text/plain":
            content_val = message.content
        else:
            try:
                parsed_content = json.loads(message.content) if message.content else {}
            except Exception:
                parsed_content = {}
            
            tool_name = function_name or parsed_content.get("name") or "unknown"
            args = parsed_content.get("arguments") or {}
            
            content_val = [
                {
                    "type": "tool-call",
                    "toolCallId": tool_call_id,
                    "toolName": tool_name,
                    "args": args,
                }
            ]
        return CoreAssistantMessage(
            role=LLMRole.assistant,
            content=content_val
        )
    elif role == LLMRole.tool:
        tool_name = "unknown"
        if function_name:
            tool_name = function_name
        else:
            try:
                content_str = message.content
                if content_str and isinstance(content_str, str) and content_str.strip().startswith("{"):
                    tool_name = json.loads(content_str).get("name", "unknown")
            except Exception:
                pass
        content_val = [
            {
                "type": "tool-result",
                "result": message.content,
                "toolCallId": tool_call_id,
                "toolName": tool_name,
            }
        ]
        return CoreToolMessage(
            role=LLMRole.tool,
            content=content_val
        )
    else:
        raise ValueError(f"Unknown LLMRole: {role}")

def assign_tool_call_id(messages: list[CoreMessage]) -> list[CoreMessage]:
    from src.shared.models.message import LLMRole

    updated_messages = list(messages)

    def should_assign_tool_call_id(msg: CoreMessage) -> bool:
        return (
            getattr(msg, "role", None) == LLMRole.tool
            and isinstance(getattr(msg, "content", None), list)
            and len(msg.content) > 0
            and isinstance(msg.content[0], dict)
            and msg.content[0].get("type") == "tool-result"
        )

    for index, message in enumerate(updated_messages):
        role = getattr(message, "role", None)
        content = getattr(message, "content", None)
        
        if (
            role == LLMRole.assistant
            and isinstance(content, list)
            and len(content) > 0
            and isinstance(content[0], dict)
            and content[0].get("type") == "tool-call"
        ):
            tool_call = content[0]
            tool_call_id = tool_call.get("toolCallId")
            
            if tool_call_id:
                next_index = index + 1
                while next_index < len(updated_messages):
                    next_message = updated_messages[next_index]
                    
                    if (
                        getattr(next_message, "role", None) != LLMRole.user
                        and should_assign_tool_call_id(next_message)
                    ):
                        next_message.content[0]["toolCallId"] = tool_call_id
                        break
                        
                    next_index += 1

    return updated_messages

def move_tool_responses_after_tool_calls(messages: list[CoreMessage]) -> list[CoreMessage]:
    from src.shared.models.message import LLMRole

    reordered_messages = list(messages)
    i = 0
    while i < len(reordered_messages):
        current_message = reordered_messages[i]

        role = getattr(current_message, "role", None)
        content = getattr(current_message, "content", None)

        if (
            role == LLMRole.assistant
            and isinstance(content, list)
            and len(content) > 0
            and isinstance(content[0], dict)
            and content[0].get("type") == "tool-call"
        ):
            tool_call_id = content[0].get("toolCallId")

            # Find the tool response index
            tool_response_index = -1
            for idx, msg in enumerate(reordered_messages):
                msg_role = getattr(msg, "role", None)
                msg_content = getattr(msg, "content", None)
                if (
                    msg_role == LLMRole.tool
                    and isinstance(msg_content, list)
                    and len(msg_content) > 0
                    and isinstance(msg_content[0], dict)
                    and msg_content[0].get("toolCallId") == tool_call_id
                ):
                    tool_response_index = idx
                    break

            if tool_response_index > i + 1:
                tool_response = reordered_messages.pop(tool_response_index)
                reordered_messages.insert(i + 1, tool_response)
                i -= 1

        i += 1

    return reordered_messages

def validate_and_insert_tool_responses(messages: list[CoreMessage]) -> list[CoreMessage]:
    from src.shared.models.message import LLMRole
    from src.core.models.core_messages import CoreToolMessage

    NO_TOOL_RESPONSE = "NO_TOOL_RESPONSE"
    updated_messages = list(messages)
    i = 0

    while i < len(updated_messages):
        message = updated_messages[i]

        role = getattr(message, "role", None)
        content = getattr(message, "content", None)

        if (
            role == LLMRole.assistant
            and isinstance(content, list)
            and len(content) > 0
            and isinstance(content[0], dict)
            and content[0].get("type") == "tool-call"
        ):
            tool_call = content[0]
            tool_call_id = tool_call.get("toolCallId")
            tool_name = tool_call.get("toolName") or "unknown"
            
            tool_response_found = False
            j = i + 1

            while j < len(updated_messages):
                next_message = updated_messages[j]
                next_role = getattr(next_message, "role", None)
                next_content = getattr(next_message, "content", None)

                if (
                    next_role == LLMRole.tool
                    and isinstance(next_content, list)
                    and len(next_content) > 0
                    and isinstance(next_content[0], dict)
                    and next_content[0].get("toolCallId") == tool_call_id
                ):
                    tool_response_found = True
                    break

                if next_role in (LLMRole.user, LLMRole.assistant):
                    j += 1
                    continue
                break

            if not tool_response_found:
                updated_messages.insert(i + 1, CoreToolMessage(
                    role=LLMRole.tool,
                    content=[{
                        "type": "tool-result",
                        "result": NO_TOOL_RESPONSE,
                        "toolCallId": tool_call_id,
                        "toolName": tool_name,
                    }]
                ))
                i += 2
                continue

        i += 1

    return updated_messages