from datetime import date, datetime
from typing import ClassVar, Literal

from pydantic import BaseModel, ConfigDict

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

    model_config: ClassVar[ConfigDict] = ConfigDict(
        json_encoders={
            datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S"),
        },
    )


class HourlyKwhUsageResponse(BaseModel):
    timestamp: datetime
    kwh: float

    model_config: ClassVar[ConfigDict] = ConfigDict(
        json_encoders={
            datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S"),
        },
    )


class DemandKwResponse(BaseModel):
    timestamp: datetime
    demand_kw: float

    model_config: ClassVar[ConfigDict] = ConfigDict(
        json_encoders={
            datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S"),
        },
    )


class BandSummaryResponse(BaseModel):
    band: Literal["peak", "shoulder", "off_peak"]
    total_kwh: float
    total_price: float
