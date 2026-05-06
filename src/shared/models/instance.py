import uuid
from typing import Optional
from pydantic import BaseModel, ConfigDict


class InstanceProps(BaseModel):
    model_config = ConfigDict(extra='allow')
    chat: Optional[dict] = None
    whitelist: Optional[list[str]] = None


class Instance(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    id: uuid.UUID
    name: str
    company_id: uuid.UUID
    master_prompt: str = ""
    props: InstanceProps = InstanceProps()