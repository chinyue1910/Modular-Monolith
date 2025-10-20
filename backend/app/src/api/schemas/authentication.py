import re
from datetime import datetime
from typing import Self

from pydantic import BaseModel, field_validator, model_validator, ConfigDict


class LoginResponse(BaseModel):
    id: int
    account: str
    name: str
    token_type: str = "bearer"
    access_token: str
    first_login: bool
    verified_at: datetime | None

    model_config = ConfigDict(
        from_attributes=True,
        json_encoders={
            datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S") if v else None,
        },
    )


class UpdatePassword(BaseModel):
    new_password: str
    old_password: str
    confirm_password: str

    @field_validator("password")
    def pwd_format_checker(cls, value):
        if re.fullmatch(r"^(?=.*[A-Za-z])(?=.*\d)[A-Za-z\d]{8,}$", value):
            return value
        raise ValueError("至少包含一個字母和一個數字，且長度至少為8個字符。")

    @model_validator(mode="after")
    def compare_pwd(self) -> Self:
        if self.confirm_password != self.new_password:
            raise ValueError("密碼和確認密碼不一致")
        return self


class PermissionModuleItem(BaseModel):
    operation_en: str
    operation_zh: str
    item_en_name: str
    item_zh_name: str
    module_en_name: str
    module_zh_name: str

    model_config = ConfigDict(from_attributes=True)


class PlantInfo(BaseModel):
    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)
