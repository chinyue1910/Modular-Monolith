from datetime import datetime

from pydantic import BaseModel, Field, field_serializer

from src.seedwork.domain.value_objects import GenericUUID


class DocumentInfo(BaseModel):
    id: GenericUUID
    name: str
    size: int | None = Field(default=None)
    created_at: datetime
    updated_at: datetime
    creator: str | None = Field(default=None)
    status: str

    @field_serializer("created_at", "updated_at")
    def serialize_datetime(self, v: datetime) -> str:
        return v.strftime("%Y-%m-%d %H:%M:%S")
