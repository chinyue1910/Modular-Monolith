from dataclasses import dataclass
from datetime import datetime, date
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
class TimeOfUseDto:
    id: GenericUUID
    version: str
    currency: str
    start_date: date
    summer_start: str
    summer_end: str


@dataclass(kw_only=True)
class FeePredictDto:
    timestamp: datetime
    price: float
    band: Literal["peak", "shoulder", "off_peak"]


@dataclass(kw_only=True)
class KwhUsageDto:
    timestamp: datetime
    kwh: float


@dataclass(kw_only=True)
class AreaKwhUsageTrendDto:
    id: GenericUUID
    name: str
    kwh_list: list[KwhUsageDto]


@dataclass(kw_only=True)
class DemandKwDto:
    timestamp: datetime
    demand_kw: float | None
    kwh: float | None


@dataclass(kw_only=True)
class BandSummaryDto:
    band: Literal["peak", "shoulder", "off_peak"]
    kwh: float
    price: float


@dataclass(kw_only=True)
class AreaKwhTotalUsageDto:
    id: GenericUUID
    name: str
    kwh: float


@dataclass(kw_only=True)
class AreaDemandKwTrendDto:
    id: GenericUUID
    name: str
    demand_kw_list: list[DemandKwDto]


@dataclass(kw_only=True)
class AreaDemandKwContractedDto:
    areas_demand_kw_list: list[AreaDemandKwTrendDto]
    exceeded_demand_kw_list: list[datetime]


@dataclass(kw_only=True)
class ContractedDemandsDto:
    timestamp: datetime
    contracted_demand: float | None = None
