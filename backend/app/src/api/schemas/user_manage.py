import re

from pydantic import BaseModel, EmailStr, Field, field_validator

from src.modules.alarm.domain.value_objects import AlertSeverity
from src.seedwork.domain.value_objects import GenericUUID


class PlantInfo(BaseModel):
    id: GenericUUID = Field(..., description="案場 ID")
    name: str = Field(..., description="案場名稱")


class RoleInfo(BaseModel):
    id: GenericUUID = Field(..., description="角色 ID")
    name: str = Field(..., description="角色名稱")


class UserInfo(BaseModel):
    id: GenericUUID = Field(..., description="使用者 ID")
    account: str = Field(..., description="使用者帳號")
    name: str = Field(..., description="使用者名稱")
    plants: list[PlantInfo] = Field(..., description="使用者案場列表")
    roles: list[RoleInfo] = Field(..., description="使用者角色列表")


class UserResponse(UserInfo):
    email: EmailStr = Field(..., description="使用者電子郵件")


class CreateUser(BaseModel):
    account: str = Field(..., description="使用者帳號")
    name: str = Field(..., description="使用者名稱")
    email: EmailStr = Field(..., description="使用者電子郵件")
    password: str = Field(..., description="使用者密碼")
    role_ids: list[GenericUUID] = Field(min_length=1, description="使用者角色 ID 列表")

    @field_validator("password")
    @classmethod
    def pwd_format_checker(cls, value: str):
        if not re.fullmatch(r"^(?=.*[A-Za-z])(?=.*\d)[A-Za-z\d]{8,}$", value):
            raise ValueError("Must contain a alphabet and a digital number")
        return value


class UpdateUser(BaseModel):
    name: str = Field(..., description="使用者名稱")
    email: EmailStr = Field(..., description="使用者電子郵件")
    alert_severity: AlertSeverity | None = Field(None, description="使用者警示等級")
    role_ids: list[GenericUUID] = Field(min_length=1, description="使用者角色 ID 列表")


class ResetPassword(BaseModel):
    password: str = Field(..., description="使用者密碼")

    @field_validator("password")
    def pwd_format_checker(cls, value: str):
        if not re.fullmatch(r"^(?=.*[A-Za-z])(?=.*\d)[A-Za-z\d]{8,}$", value):
            raise ValueError("Must contain a alphabet and a digital number")
        return value
