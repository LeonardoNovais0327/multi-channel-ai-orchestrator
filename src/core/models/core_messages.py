from typing import Dict, Any, Optional, Union, Literal, Annotated
from pydantic import BaseModel, Field
from src.shared.models.message import LLMRole

class CoreSystemMessage(BaseModel):
    role: Literal["system"] = "system"
    content: str
    providerOptions: Optional[Dict[str, Any]] = None

class CoreUserMessage(BaseModel):
    role: Literal["user"] = "user"
    content: str
    providerOptions: Optional[Dict[str, Any]] = None

class CoreAssistantMessage(BaseModel):
    role: Literal["assistant"] = "assistant"
    content: Union[str, list[Dict[str, Any]]]
    providerOptions: Optional[Dict[str, Any]] = None

class CoreToolMessage(BaseModel):
    role: Literal["tool"] = "tool"
    tool_call_id: str
    name: str
    content: Union[str, list[Dict[str, Any]]]
    providerOptions: Optional[Dict[str, Any]] = None

CoreMessage = Annotated[
    Union[CoreSystemMessage, CoreUserMessage, CoreAssistantMessage, CoreToolMessage],
    Field(discriminator='role')
]
