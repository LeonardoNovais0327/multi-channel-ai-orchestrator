from typing import Dict, Any, Optional, Union, Literal, Annotated
from pydantic import BaseModel, Field
from src.shared.models.message import LLMRole

class CoreSystemMessage(BaseModel):
    role: Literal[LLMRole.system] = LLMRole.system
    content: str
    providerOptions: Optional[Dict[str, Any]] = None

class CoreUserMessage(BaseModel):
    role: Literal[LLMRole.user] = LLMRole.user
    content: str
    providerOptions: Optional[Dict[str, Any]] = None

class CoreAssistantMessage(BaseModel):
    role: Literal[LLMRole.assistant] = LLMRole.assistant
    content: Union[str, list[Dict[str, Any]]]
    providerOptions: Optional[Dict[str, Any]] = None

class CoreToolMessage(BaseModel):
    role: Literal[LLMRole.tool] = LLMRole.tool
    content: Union[str, list[Dict[str, Any]]]
    providerOptions: Optional[Dict[str, Any]] = None

CoreMessage = Annotated[
    Union[CoreSystemMessage, CoreUserMessage, CoreAssistantMessage, CoreToolMessage],
    Field(discriminator='role')
]
