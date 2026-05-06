import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class UserProps(BaseModel):
    model_config = ConfigDict(extra="allow")
    messagingIdentifier: Optional[str] = None
    originalIdentifier: Optional[str] = None
    externalContactId: Optional[str] = None
    salesUserId: Optional[str] = None


class User(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    id: uuid.UUID
    name: Optional[str] = None
    email: Optional[str] = None
    phoneNumber: Optional[str] = Field(default=None, alias="phone_number")
    companyId: Optional[uuid.UUID] = Field(default=None, alias="company_id")
    companyName: Optional[str] = None
    props: UserProps = UserProps()
    bannedAt: Optional[datetime] = Field(default=None, alias="banned_at")
    deletedAt: Optional[datetime] = Field(default=None, alias="deleted_at")
