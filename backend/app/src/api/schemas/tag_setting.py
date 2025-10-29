from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from src.seedwork.domain.value_objects import GenericUUID


class TagInfo(BaseModel):
    id: GenericUUID = Field(..., description="點位 ID")
    name: str | None = Field(None, description="點位名稱")
    topic: str = Field(..., description="點位主題")
    control: bool = Field(..., description="是否可控")
    remark: str | None = Field(None, description="備註")
    tag_uid: str = Field(..., description="點位唯一識別碼")


class TagResponse(TagInfo):
    plant_id: GenericUUID = Field(..., description="案場 ID")
    plant_name: str = Field(..., description="案場名稱")
    gateway_name: str = Field(..., description="所屬收集器名稱")
    created_at: datetime = Field(..., description="建立時間")
    updated_at: datetime = Field(..., description="更新時間")

    model_config = ConfigDict(json_encoders={datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S")})


class CreateTag(BaseModel):
    client_id: str = Field(..., description="Client ID")
    name: str = Field(..., description="點位名稱")
    topic: str = Field(..., description="點位主題")
    control: bool = Field(..., description="是否可控")


class UpdateTag(BaseModel):
    name: str = Field(..., description="點位名稱")
    remark: str | None = Field(None, description="備註")
