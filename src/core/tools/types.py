from pydantic import BaseModel, Field
from typing import Dict, Any, List, Callable

class ToolInputSchema(BaseModel):
    type: str = "object"
    properties: Dict[str, Any] = Field(default_factory=dict)
    required: List[str] = Field(default_factory=list)

class LocalTool(BaseModel):
    name: str
    description: str
    input_schema: ToolInputSchema
    handler: Callable[..., Any]
