import uuid

from pydantic import EmailStr, BaseModel, ConfigDict, Field


class RegistrationRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, description="Password must be at least 8 characters long")


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    email: EmailStr

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"

