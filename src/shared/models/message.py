from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Literal, Union

LLMRole = Literal["system", "user", "assistant", "tool"]
MessageActors = Literal["user", "system", "assistant", "function"]

class Message(BaseModel):
    id: str
    origin: str = Field(alias="from")
    destiny: str = Field(alias="to")
    type: str
    content: str
    metadata: MessageMetadata
    actor: MessageActors
    created_at: Optional[str] = Field(default=None, alias="createdAt")
    

class MessageMetadata(BaseModel):
    model_config = ConfigDict(extra="allow")
    unique_id: Optional[str] = Field(default=None, alias="#uniqueId")
    tool_call: Optional[str] = Field(default=None, alias="tool_call")
    message_emitter: Optional[Union[Literal["Human"], LLMRole]] = Field(default=None, alias="message_emitter")
    