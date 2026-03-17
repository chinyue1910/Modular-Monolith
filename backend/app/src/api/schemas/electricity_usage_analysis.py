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
    summer_start: str
    summer_end: str

    @field_serializer("start_date")
    def serialize_start_date(self, value: date) -> str:
        return value.strftime("%Y-%m-%d")


class AreaInfo(TariffInfo): ...


class HourlyFeePredictResponse(BaseModel):
    timestamp: datetime
    price: float
    band: Literal["peak", "shoulder", "off_peak"]

    @field_serializer("timestamp")
    def serialize_timestamp(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%d %H:%M:%S")


class DemandKwResponse(BaseModel):
    timestamp: datetime
    demand_kw: float | None = None
    kwh: float | None = None

    @field_serializer("timestamp")
    def serialize_timestamp(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%d %H:%M:%S")
