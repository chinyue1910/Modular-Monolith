from datetime import date
from typing import Literal

from pydantic import BaseModel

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


class BandSummaryResponse(BaseModel):
    band: Literal["peak", "shoulder", "off_peak"]
    total_kwh: float
    total_price: float
