import re
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from src.modules.authentication.domain.value_objects import AlarmLevel


class PlantInfo(BaseModel):
    id: UUID
    name: str


class RoleInfo(BaseModel):
    id: UUID
    name: str


class UserInfo(BaseModel):
    id: UUID
    account: str
    name: str
    plants: list[PlantInfo] = []
    roles: list[RoleInfo] = []

    model_config = ConfigDict(from_attributes=True)


class UserResponse(UserInfo):
    email: EmailStr

    model_config = ConfigDict(from_attributes=True)


class CreateUser(BaseModel):
    account: str
    name: str
    email: EmailStr
    password: str
    tenant_id: int | None = None
    role_ids: list[int] = Field(min_length=1)

    @field_validator("password")
    def pwd_format_checker(cls, value):
        if not re.fullmatch(r"^(?=.*[A-Za-z])(?=.*\d)[A-Za-z\d]{8,}$", value):
            raise ValueError("Must contain a alphabet and a digital number")
        return value


class UpdateUser(BaseModel):
    name: str
    email: EmailStr
    role_ids: list[int] = Field(min_length=1)
    alarm_level: AlarmLevel | None = None

    model_config = ConfigDict(use_enum_values=True)


class ResetPassword(BaseModel):
    password: str

    @field_validator("password")
    def pwd_format_checker(cls, value):
        if not re.fullmatch(r"^(?=.*[A-Za-z])(?=.*\d)[A-Za-z\d]{8,}$", value):
            raise ValueError("Must contain a alphabet and a digital number")
        return value
