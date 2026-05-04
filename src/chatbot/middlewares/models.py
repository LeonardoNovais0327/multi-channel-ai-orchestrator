from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from src.core.models import MessageActors

class IncomingMessagePayload(BaseModel):
    id: str
    origin: str = Field(alias="from")
    destiny: str = Field(alias="to")
    type: str
    content: str
    metadata: Dict[str, Any]
    actor: Optional[MessageActors]