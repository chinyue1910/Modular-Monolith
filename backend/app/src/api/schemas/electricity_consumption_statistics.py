from pydantic import BaseModel, field_serializer
from datetime import datetime
from src.seedwork.domain.value_objects import GenericUUID


class AreaInfo(BaseModel):
    id: GenericUUID
    name: str


class KwhUsage(BaseModel):
    timestamp: datetime
    kwh: float

    @field_serializer("timestamp")
    def serialize_timestamp(self, timestamp: datetime | None) -> str | None:
        return timestamp.strftime("%Y-%m-%d %H:%M:%S") if timestamp else None
