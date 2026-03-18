from datetime import datetime
from pydantic import BaseModel, field_serializer

from src.seedwork.domain.value_objects import GenericUUID


class DeviceInfo(BaseModel):
    id: GenericUUID
    name: str


class KwhUsage(BaseModel):
    timestamp: datetime
    kwh: float

    @field_serializer("timestamp")
    def serialize_timestamp(self, timestamp: datetime) -> str:
        return timestamp.strftime("%Y-%m-%d %H:%M:%S")


class DeviceKwhUsageTrend(DeviceInfo):
    kwh_list: list[KwhUsage]


class DeviceKwhTotalUsage(DeviceInfo):
    kwh: float


class DeviceCarbonEmission(DeviceInfo):
    co2: float


class DemandKw(BaseModel):
    timestamp: datetime
    demand_kw: float | None = None

    @field_serializer("timestamp")
    def serialize_timestamp(self, timestamp: datetime) -> str:
        return timestamp.strftime("%Y-%m-%d %H:%M:%S")


class DeviceDemandKwTrend(DeviceInfo):
    demand_kw_list: list[DemandKw]
