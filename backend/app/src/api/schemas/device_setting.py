from pydantic import BaseModel, Field

from src.seedwork.domain.value_objects import GenericUUID, DeviceTypeEnum


class DeviceInfo(BaseModel):
    id: GenericUUID = Field(..., description="Device ID")
    name: str = Field(..., description="Device 名稱")
    device_type: str = Field(..., description="Device 類型")
    plant_id: GenericUUID = Field(..., description="所屬案場 ID")
    plant_name: str | None = Field(None, description="所屬案場名稱")
    creator: str | None = Field(None, description="建立者")


class SensorTagInfo(BaseModel):
    id: GenericUUID = Field(..., description="點位 ID")
    name: str | None = Field(None, description="點位名稱")
    data_type: str = Field(..., description="點位資料類型")
    topic: str = Field(..., description="點位主題")


class DeviceResponse(DeviceInfo):
    sensor_tags: list[SensorTagInfo] = Field(..., description="設備點位列表")


class SensorTagMetadata(BaseModel):
    sensor_tag_id: GenericUUID = Field(..., description="感測標籤 ID")
    attribute_name: str = Field(..., description="對應的設備屬性名稱")


class DeviceAttributeMetaData(BaseModel):
    en_name: str = Field(..., description="屬性英文名稱")
    zh_name: str = Field(..., description="屬性中文名稱")
    unit: str


class DeviceTypeMetadata(BaseModel):
    en_name: str = Field(..., description="Device 類型英文名稱")
    zh_name: str = Field(..., description="Device 類型中文名稱")
    required_attributes: list[DeviceAttributeMetaData] = Field(
        default_factory=list, description="此類型 Device 所需的屬性名稱與說明"
    )


class CreateDevice(BaseModel):
    name: str = Field(..., description="Device 名稱")
    device_type: DeviceTypeEnum = Field(..., description="Device 類型")
    sensor_tag_metadata: list[SensorTagMetadata] = Field(
        ..., description="感測標籤對應的設備屬性列表"
    )


class UpdateDevice(CreateDevice): ...
