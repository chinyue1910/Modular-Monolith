from datetime import datetime

from pydantic import BaseModel, ConfigDict

from src.seedwork.domain.value_objects import GenericUUID


class TagInfo(BaseModel):
    id: GenericUUID
    name: str | None = None
    topic: str
    control: bool
    remark: str | None = None
    tag_uid: str


class TagResponse(TagInfo):
    plant_id: GenericUUID
    plant_name: str
    gateway_name: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True, json_encoders={datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S")}
    )


class CreateTag(BaseModel):
    client_id: str
    name: str
    topic: str
    control: bool


class UpdateTag(BaseModel):
    name: str
    remark: str | None = None
