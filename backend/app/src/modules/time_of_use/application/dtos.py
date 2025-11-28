from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class NodeDto:
    id: GenericUUID
    name: str


@dataclass(kw_only=True)
class TariffDto:
    id: GenericUUID
    name: str


@dataclass(kw_only=True)
class ElectricFeePredictDto:
    timestamp: datetime
    twd: float
    hourly_band: Literal["peak", "shoulder", "off_peak"]


@dataclass(kw_only=True)
class ElectricKwhUsageDto:
    timestamp: datetime
    kwh: float
