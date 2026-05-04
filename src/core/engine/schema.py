from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from src.shared.models.message import Message
from src.shared.models.instance import Instance

class GenerateAiCompletionParams(BaseModel):
    instance: Optional[Instance] = None
    chat_messages: List[Message]
    tools: Optional[List[Dict[str, Any]]] = None