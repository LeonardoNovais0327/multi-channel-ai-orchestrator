from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, Literal

InstanceTypes = Literal["MANAGER", "SELLER", "DEBT_COLLECTOR", "CUSTOMER_SERVICE"]
class Instance(BaseModel):
    id: int
    name: str
    type: InstanceTypes = Field(default="MANAGER")
    partner_id: str = Field(alias="partnerId")
    special_instructions: str = Field(alias="specialInstructions")
    
    