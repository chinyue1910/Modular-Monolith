from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from src.seedwork.domain.value_objects import GenericUUID


class LineBotInfo(BaseModel):
    id: GenericUUID = Field(..., description="LINE Bot ID")
    channel_name: str = Field(..., description="Channel Name")


class LineAccountInfo(BaseModel):
    id: GenericUUID = Field(..., description="LINE 帳號 ID")
    line_user_id: str = Field(..., description="LINE User ID")
    name: str = Field(..., description="顯示名稱")
    active: bool = Field(..., description="是否啟用")
    remark: str | None = Field(None, description="備註")


class UpdateLineAccount(BaseModel):
    active: bool = Field(..., description="是否啟用")
    remark: str | None = Field(None, description="備註")
