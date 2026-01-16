from datetime import datetime

from pydantic import BaseModel, field_serializer, Field
from src.seedwork.domain.value_objects import GenericUUID


class SensorTagInfo(BaseModel):
    id: GenericUUID = Field(..., description="點位 ID")
    name: str | None = Field(None, description="點位名稱")
    topic: str = Field(..., description="點位主題")


class ScadaInfo(BaseModel):
    id: GenericUUID = Field(..., description="SCADA ID")
    name: str = Field(..., description="SCADA 名稱")
    active: bool = Field(..., description="是否啟用")
    creator: str = Field(..., description="建立者")
    created_at: datetime = Field(..., description="建立時間")

    @field_serializer("created_at")
    def serialize_created_at(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%d %H:%M:%S")


class ScadaResponse(ScadaInfo):
    json_setting: str | None = Field(None, description="SCADA 設定(JSON)")
    page: str | None = Field(None, description="頁面名稱")
    path: str | None = Field(None, description="路徑")
    plant_id: GenericUUID = Field(..., description="案場 ID")
    plant_name: str = Field(..., description="案場名稱")


class CreateScada(BaseModel):
    name: str = Field(..., description="SCADA 名稱")
    active: bool = Field(True, description="是否啟用")
    page: str = Field(..., description="頁面名稱")
    path: str = Field(..., description="路徑")


class UpdateScada(CreateScada):
    json_setting: str | None = Field(None, description="SCADA 設定(JSON)")


class ScadaModuleItemInfo(BaseModel):
    id: GenericUUID = Field(..., description="SCADA 模組項目 ID")
    item_en_name: str = Field(..., description="SCADA 模組項目英文名稱")
    item_zh_name: str = Field(..., description="SCADA 模組項目中文名稱")
    image_name: str | None = Field(None, description="SCADA 模組項目圖片名稱")


class ScadaModuleInfo(BaseModel):
    id: GenericUUID = Field(..., description="SCADA 模組 ID")
    module_en_name: str = Field(..., description="SCADA 模組英文名稱")
    module_zh_name: str = Field(..., description="SCADA 模組中文名稱")
    scada_module_items: list[ScadaModuleItemInfo] = Field(..., description="SCADA 模組項目列表")
