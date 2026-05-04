import logging
import litellm
from typing import List
from src.shared.models.message import Message
logger = logging.getLogger(__name__)

class AIClient:
    def __init__(self, model: str):
        self.model = model

    async def get_messages_completion(
        self, 
        messages: List[Message], 
        tools,
        system_prompt: str,
        memory: str,
        new_message: Message,
    ):
        logger.info(f"Calling LiteLLM with model: {self.model}, messages: {len(messages)}, tools: {len(tools) if tools else 0}")
        
        # Ensure messages are dicts (LiteLLM expects OpenAI format dicts)
        formatted_messages = [
            m.model_dump(by_alias=True) if hasattr(m, 'model_dump') else m 
            for m in messages
        ]
        
        params = {
            "model": self.model,
            "messages": formatted_messages,
        }
        
        if tools:
            formatted_tools = []
            for t in tools:
                if "function" not in t and "inputSchema" in t:
                    formatted_tools.append({
                        "type": "function",
                        "function": {
                            "name": t.get("name"),
                            "description": t.get("description", ""),
                            "parameters": t.get("inputSchema", {})
                        }
                    })
                else:
                    formatted_tools.append(t)
            
            params["tools"] = formatted_tools
            
        try:
            response = await litellm.acompletion(**params)
            logger.info("LiteLLM completion successful.")
            
            # Returns OpenAI-compatible message object
            return response.choices[0].message
            
        except Exception as e:
            logger.error(f"LiteLLM call failed: {str(e)}")
            raise e
