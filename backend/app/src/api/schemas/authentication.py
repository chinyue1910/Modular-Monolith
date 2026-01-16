import re
from datetime import datetime
from typing import Self

from pydantic import BaseModel, field_validator, model_validator, Field, field_serializer
from src.seedwork.domain.value_objects import GenericUUID


class LoginResponse(BaseModel):
    id: GenericUUID = Field(..., description="User ID")
    account: str = Field(..., description="帳戶")
    name: str = Field(..., description="使用者名稱")
    token_type: str = Field("bearer", description="Token Type")
    access_token: str = Field(..., description="Access Token")
    first_login: bool = Field(..., description="是否首次登入")
    verified_at: datetime | None = Field(None, description="驗證時間")

    @field_serializer("verified_at")
    def serialize_verified_at(self, value: datetime | None) -> str | None:
        return value.strftime("%Y-%m-%d %H:%M:%S") if value else None


class UpdatePassword(BaseModel):
    new_password: str = Field(..., description="新密碼")
    old_password: str = Field(..., description="舊密碼")
    confirm_password: str = Field(..., description="確認新密碼")

    @field_validator("new_password")
    @classmethod
    def pwd_format_checker(cls, value: str) -> str:
        if re.fullmatch(r"^(?=.*[A-Za-z])(?=.*\d)[A-Za-z\d]{8,}$", value):
            return value
        raise ValueError("至少包含一個字母和一個數字，且長度至少為8個字符。")

    @model_validator(mode="after")
    def compare_pwd(self) -> Self:
        if self.confirm_password != self.new_password:
            raise ValueError("密碼和確認密碼不一致")
        return self


class PermissionModuleItem(BaseModel):
    operation_en: str = Field(..., description="操作名稱(英文)")
    operation_zh: str = Field(..., description="操作名稱(中文)")
    item_en_name: str = Field(..., description="模組項目名稱(英文)")
    item_zh_name: str = Field(..., description="模組項目名稱(中文)")
    module_en_name: str = Field(..., description="模組名稱(英文)")
    module_zh_name: str = Field(..., description="模組名稱(中文)")


class PlantInfo(BaseModel):
    id: GenericUUID = Field(..., description="案場ID")
    name: str = Field(..., description="案場名稱")
