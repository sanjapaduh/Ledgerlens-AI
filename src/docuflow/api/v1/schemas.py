import uuid

from pydantic import EmailStr, BaseModel, ConfigDict


class RegistrationRequest(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    email: EmailStr

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"

