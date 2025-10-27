from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ScadaInfo(BaseModel):
    id: int
    name: str
    active: bool
    creator: str
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
        json_encoders={datetime: lambda value: value.strftime("%Y-%m-%d %H:%M:%S")},
    )


class ScadaResponse(ScadaInfo):
    json_setting: str | None
    page: str | None = None
    path: str | None = None
    plant_id: int
    plant_name: str | None = None


class CreateScada(BaseModel):
    name: str
    active: bool = True
    page: str
    path: str


class UpdateScada(BaseModel):
    name: str
    active: bool = True
    page: str
    path: str
    json_setting: str | None = None


class ScadaModuleItemInfo(BaseModel):
    id: int
    item_en_name: str
    item_zh_name: str
    image_name: str | None

    model_config = ConfigDict(from_attributes=True)


class ScadaModuleInfo(BaseModel):
    id: int
    module_en_name: str
    module_zh_name: str
    scada_module_items: list[ScadaModuleItemInfo]

    model_config = ConfigDict(from_attributes=True)
