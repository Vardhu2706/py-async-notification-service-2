from pydantic import BaseModel, Field, EmailStr
from typing import Optional, Literal
from uuid import UUID

Channel = Literal["email", "sms", "push"]

class CreateNotifications(BaseModel):
    channel: Channel
    to: EmailStr | str
    subject: Optional[str] = None
    body: Optional[str] = None
    
class Notifications(BaseModel):
    id: UUID
    user_id: str
    channel: str
    to: str
    subject: Optional[str]
    body: Optional[str]
    status: str
    attempts: int
    last_error: Optional[str]