from datetime import datetime
from src.seedwork.domain.value_objects import GenericUUID

from pydantic import BaseModel, ConfigDict, Field


class PlantInfo(BaseModel):
    id: GenericUUID = Field(..., description="案場 ID")
    name: str = Field(..., description="案場名稱")
    city: str | None = Field(None, description="城市")


class PlantResponse(PlantInfo):
    plant_uid: str = Field(..., description="案場識別碼")
    country: str | None = Field(None, description="國家")
    state: str | None = Field(None, description="州/省")
    city: str | None = Field(None, description="城市")
    address: str | None = Field(None, description="地址")
    longitude: float | None = Field(None, ge=-180, le=180, description="經度")
    latitude: float | None = Field(None, gt=-90, le=90, description="緯度")
    created_at: datetime = Field(..., description="建立時間")
    creator: str | None = Field(None, description="建立者")

    model_config = ConfigDict(json_encoders={datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S")})


class UpdatePlant(BaseModel):
    name: str = Field(..., description="案場名稱")
    country: str | None = Field(None, description="國家")
    state: str | None = Field(None, description="州/省")
    city: str | None = Field(None, description="城市")
    address: str | None = Field(None, description="地址")
    longitude: float | None = Field(None, ge=-180, le=180, description="經度")
    latitude: float | None = Field(None, gt=-90, le=90, description="緯度")
    remark: str | None = Field(None, description="備註")


class CreatePlant(UpdatePlant):
    plant_uid: str = Field(..., description="案場識別碼")
    tenant_id: GenericUUID | None = Field(None, description="租戶 ID")
