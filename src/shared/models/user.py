from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict

class AffiliateStatus(BaseModel):
    lastIdentification: datetime

class UserProps(BaseModel):
    model_config = ConfigDict(extra="allow")

    messagingIdentifier: Optional[str]
    originalIdentifier: Optional[str] = None
    
    externalContactId: Optional[str] = None
    salesUserId: Optional[str]

class User(BaseModel):
    id: str
    partnerId: str
    partnerName: Optional[str] = None
    name: Optional[str] = None
    email: Optional[str] = None
    phoneNumber: Optional[str] = None
    createdAt: datetime
    updatedAt: datetime
    deletedAt: Optional[datetime] = None
    bannedAt: Optional[datetime] = None
    props: UserProps
