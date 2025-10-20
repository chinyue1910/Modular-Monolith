from datetime import datetime
from typing import TYPE_CHECKING, Annotated, Self

from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, ConfigDict, conlist

from src.model.rich_menu import RichMenuType

if TYPE_CHECKING:
    from src.model import LineBot


class LineBotInfo(BaseModel):
    id: int
    channel_id: str
    channel_name: str
    channel_secret: str
    channel_access_token: str
    plants_name: list[str]
    verified_at: datetime | None = None

    model_config = ConfigDict(
        from_attributes=True, json_encoders={datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S")}
    )

    @classmethod
    def from_orm(cls, line_bot: "LineBot") -> Self:
        return cls(
            **jsonable_encoder(line_bot), plants_name=[plant.name for plant in line_bot.plants]
        )


class RichMenuInfo(BaseModel):
    id: int
    name: str
    rich_menu_type: RichMenuType

    model_config = ConfigDict(from_attributes=True)


class LineBotResponse(LineBotInfo):
    rich_menus: list[RichMenuInfo] = []

    @classmethod
    def from_orm(cls, line_bot: "LineBot") -> Self:
        return cls(
            **super().from_orm(line_bot).model_dump(exclude={"rich_menus"}),
            rich_menus=line_bot.rich_menus,
        )


class UpdateLineBot(BaseModel):
    plant_ids: Annotated[list[int], conlist(int, min_length=1)]


class CreateLineBot(UpdateLineBot):
    channel_id: str
    channel_name: str
    channel_secret: str
    channel_access_token: str


class CreateRichMenu(BaseModel):
    rich_menu_type: RichMenuType
    rich_menu_setting: str