from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Literal, Union

from enum import StrEnum

class LLMRole(StrEnum):
    system = "system"
    user = "user"
    assistant = "assistant"
    tool = "tool"

class MessageMetadata(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)
    unique_id: Optional[str] = Field(default=None, alias="#uniqueId")
    tool_call: Optional[str] = Field(default=None, alias="tool_call")
    message_emitter: Optional[Union[Literal["Human"], LLMRole]] = Field(default=None, alias="message_emitter")
    tunnel_originator: Optional[str] = Field(default=None, alias="#tunnel_originator")

class Message(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    id: str
    origin: str = Field(alias="from")
    destiny: str = Field(alias="to")
    type: str
    content: str
    metadata: MessageMetadata
    actor: LLMRole
    created_at: Optional[str] = Field(default=None, alias="createdAt")
    