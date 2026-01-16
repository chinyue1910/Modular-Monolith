from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, field_serializer, Field, conlist

from src.modules.notification.domain.value_object import Action, RichMenuType
from src.seedwork.domain.value_objects import GenericUUID


class PlantInfo(BaseModel):
    id: GenericUUID = Field(..., description="案場 ID")
    name: str = Field(..., description="案場名稱")


class LineBotInfo(BaseModel):
    id: GenericUUID = Field(..., description="LINE Bot ID")
    channel_name: str = Field(..., description="Channel Name")
    plant_names: list[str] = Field(..., description="綁定案場名稱列表")
    verified_at: datetime | None = Field(None, description="驗證時間")

    @field_serializer("verified_at")
    def serialize_verified_at(self, value: datetime | None) -> str | None:
        return value.strftime("%Y-%m-%d %H:%M:%S") if value else None


class RichMenuInfo(BaseModel):
    id: GenericUUID
    rich_menu_setting: str
    rich_menu_type: RichMenuType | None


class LineBotResponse(LineBotInfo):
    channel_id: str = Field(..., description="Channel ID")
    channel_secret: str = Field(..., description="Channel Secret")
    channel_access_token: str = Field(..., description="Channel Access Token")
    rich_menus: list[RichMenuInfo] = []


class UpdateLineBot(BaseModel):
    channel_id: str
    channel_name: str
    channel_secret: str
    channel_access_token: str


class CreateLineBot(UpdateLineBot):
    plant_ids: Annotated[list[GenericUUID], conlist(GenericUUID, min_length=1)]


class SetRichMenuType(BaseModel):
    rich_menu_type: RichMenuType


class PostBackData(BaseModel):
    action: Action
    plant_id: GenericUUID | None = None
