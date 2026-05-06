from pydantic import BaseModel, Field, ConfigDict
from typing import Dict, Any, Optional

class Chat(BaseModel):
    id: str
    instance_id: str
    user_id: str
    current_desk_ticket: Optional[str]
    props: Optional[ChatProps]

class ChatProps(BaseModel):
    model_config = ConfigDict(extra="allow")
    deal_id: Optional[str] = Field(default=None, alias="dealId")
    current_agent: Optional[str] = Field(default=None, alias="currentAgent")