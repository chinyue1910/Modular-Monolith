import re

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from src.modules.authentication.domain.value_objects import AlarmLevel
from src.seedwork.domain.value_objects import GenericUUID


class PlantInfo(BaseModel):
    id: GenericUUID
    name: str


class RoleInfo(BaseModel):
    id: GenericUUID
    name: str


class UserInfo(BaseModel):
    id: GenericUUID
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
    tenant_id: GenericUUID | None = None
    role_ids: list[GenericUUID] = Field(min_length=1)

    @field_validator("password")
    def pwd_format_checker(cls, value):
        if not re.fullmatch(r"^(?=.*[A-Za-z])(?=.*\d)[A-Za-z\d]{8,}$", value):
            raise ValueError("Must contain a alphabet and a digital number")
        return value


class UpdateUser(BaseModel):
    name: str
    email: EmailStr
    alarm_level: AlarmLevel | None = None
    role_ids: list[GenericUUID] = Field(min_length=1)

    model_config = ConfigDict(use_enum_values=True)


class ResetPassword(BaseModel):
    password: str

    @field_validator("password")
    def pwd_format_checker(cls, value):
        if not re.fullmatch(r"^(?=.*[A-Za-z])(?=.*\d)[A-Za-z\d]{8,}$", value):
            raise ValueError("Must contain a alphabet and a digital number")
        return value
