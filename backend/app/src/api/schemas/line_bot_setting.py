from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, conlist

from src.modules.third_party.domain.value_object import Action, RichMenuType
from src.seedwork.domain.value_objects import GenericUUID


class PlantInfo(BaseModel):
    id: GenericUUID = Field(..., description="案場 ID")
    name: str = Field(..., description="案場名稱")


class LineBotInfo(BaseModel):
    id: GenericUUID = Field(..., description="LINE Bot ID")
    channel_name: str = Field(..., description="Channel Name")
    plant_names: list[str] = Field(..., description="綁定案場名稱列表")
    verified_at: datetime | None = Field(None, description="驗證時間")

    model_config = ConfigDict(json_encoders={datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S")})


class RichMenuInfo(BaseModel):
    id: GenericUUID
    name: str
    rich_menu_type: RichMenuType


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
    plant_ids: Annotated[list[GenericUUID], conlist(GenericUUID, min_length=1)]


class CreateLineBot(UpdateLineBot):
    pass


class CreateRichMenu(BaseModel):
    rich_menu_type: RichMenuType
    rich_menu_setting: str


class PostBackData(BaseModel):
    action: Action
    plant_id: GenericUUID | None = None
