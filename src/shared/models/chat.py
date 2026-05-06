import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class ChatProps(BaseModel):
    model_config = ConfigDict(extra="allow")
    deal_id: Optional[str] = None
    current_agent: Optional[str] = None


class Chat(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    id: uuid.UUID
    instance_id: uuid.UUID
    contact_id: uuid.UUID
    status: str = "Open"
    last_message: Optional[datetime] = None
    props: ChatProps = ChatProps()