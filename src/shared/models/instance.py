from pydantic import BaseModel, Field

class Instance(BaseModel):
    id: int
    name: str
    partner_id: str = Field(alias="partnerId")
    special_instructions: str = Field(alias="specialInstructions")
    
    