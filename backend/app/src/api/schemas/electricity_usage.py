from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, field_serializer

from src.seedwork.domain.value_objects import GenericUUID


class TariffInfo(BaseModel):
    id: GenericUUID
    name: str


class TimeOfUseResponse(BaseModel):
    id: GenericUUID
    version: str
    currency: str
    start_date: date
    summer_start: date
    summer_end: date


class AreaInfo(TariffInfo): ...


class HourlyFeePredictResponse(BaseModel):
    timestamp: datetime
    price: float
    band: Literal["peak", "shoulder", "off_peak"]

    @field_serializer("timestamp")
    def serialize_timestamp(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%d %H:%M:%S")


class HourlyKwhUsageResponse(BaseModel):
    timestamp: datetime
    kwh: float

    @field_serializer("timestamp")
    def serialize_timestamp(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%d %H:%M:%S")


class DemandKwResponse(BaseModel):
    timestamp: datetime
    demand_kw: float

    @field_serializer("timestamp")
    def serialize_timestamp(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%d %H:%M:%S")


class BandSummaryResponse(BaseModel):
    band: Literal["peak", "shoulder", "off_peak"]
    total_kwh: float
    total_price: float
