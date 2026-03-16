from pydantic import BaseModel, field_serializer
from datetime import datetime
from src.seedwork.domain.value_objects import GenericUUID


class AreaInfo(BaseModel):
    id: GenericUUID
    name: str


class DemandKwInfo(BaseModel):
    timestamp: datetime
    demand_kw: float | None

    @field_serializer("timestamp")
    def serialize_timestamp(self, timestamp: datetime | None) -> str | None:
        return timestamp.strftime("%Y-%m-%d %H:%M:%S") if timestamp else None


class AreaDemandKwInfo(AreaInfo):
    demand_kw: list[DemandKwInfo]


class AreaDemandKwResponse(BaseModel):
    areas_demand_kw_list: list[AreaDemandKwInfo]
    exceeded_demand_kw_list: list[datetime]

    @field_serializer("exceeded_demand_kw_list")
    def serialize_exceeded_demand_kw_list(self, timestamps: list[datetime]) -> list[str]:
        return [ts.strftime("%Y-%m-%d %H:%M:%S") for ts in timestamps]
