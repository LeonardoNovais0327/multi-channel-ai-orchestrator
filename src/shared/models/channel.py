from typing import Optional
from pydantic import BaseModel, ConfigDict
import uuid

class ChannelCredentials(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: Optional[str] = None
    

class Channel(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    id: uuid.UUID
    company_id: uuid.UUID
    type: str
    provider: str
    credentials: ChannelCredentials = ChannelCredentials()
    stamp: bool
    instance_id: uuid.UUID