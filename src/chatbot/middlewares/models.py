from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from src.shared.models import LLMRole

class IncomingMessagePayload(BaseModel):
    id: str
    origin: str = Field(alias="from")
    destiny: str = Field(alias="to")
    type: str
    content: str
    metadata: Dict[str, Any]
    actor: Optional[LLMRole]