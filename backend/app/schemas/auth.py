from pydantic import BaseModel, Field, field_validator
from app.validators import valid_email

class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=180)
    password: str = Field(min_length=8, max_length=128)

    @field_validator('email')
    @classmethod
    def check_email(cls, value: str) -> str:
        value = value.strip()
        if not valid_email(value):
            raise ValueError('E-mail inválido.')
        return value

class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    email: str | None = Field(default=None, min_length=5, max_length=180)
    password: str | None = Field(default=None, min_length=8, max_length=128)
    is_active: bool | None = None

    @field_validator('email')
    @classmethod
    def check_email(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not valid_email(value):
            raise ValueError('E-mail inválido.')
        return value

class LoginRequest(BaseModel):
    email: str
    password: str

class UserOut(BaseModel):
    id: int
    name: str
    email: str
    role: str
    is_active: bool
    model_config = {"from_attributes": True}

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
