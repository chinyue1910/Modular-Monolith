from datetime import datetime
from typing import TYPE_CHECKING, Self

from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, ConfigDict

if TYPE_CHECKING:
    from src.model import Tag, Scada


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

    @classmethod
    def from_orm(cls, scada: "Scada") -> Self:
        return cls(
            **jsonable_encoder(scada),
            creator=scada.creator,
            plant_name=scada.plant.name,
        )


class CreateScada(BaseModel):
    name: str


class UpdateScada(BaseModel):
    name: str | None = None
    active: bool | None = None
    page: str | None = None
    path: str | None = None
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


class TagInfo(BaseModel):
    id: int
    name: str | None
    topic: str
    column: str | None
    control: bool
    remark: str | None
    tag_uid: str
    column: str
    device_name: str | None
    station_name: str | None
    gateway_name: str | None

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_orm(cls, tag: "Tag") -> Self:
        return cls(
            **jsonable_encoder(tag),
            device_name=tag.node.name if tag.node_id else None,
            station_name=tag.node.parent.name if tag.node_id and tag.node.parent_id else None,
            gateway_name=tag.gateway.name if tag.gateway_id else None,
        )
