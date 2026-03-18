from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Literal
from zoneinfo import ZoneInfo

from src.seedwork.domain.entities import AggregateRoot, Entity
from src.seedwork.domain.value_objects import GenericUUID

from .value_objects import (
    BasicFee,
    DemandRateConfig,
    EnergyRateConfig,
    PeriodConfig,
    SeasonTimeConfig,
)


@dataclass(kw_only=True)
class Tariff(Entity):
    _is_summer: Callable[[datetime], bool] = field(metadata={"description": "夏季判斷函數"})

    name: str = field(metadata={"description": "電價方案名稱"})
    basic_fee: BasicFee | None = field(default=None, metadata={"description": "基本費配置"})
    time_range: SeasonTimeConfig = field(metadata={"description": "時間範圍配置"})
    energy_rate: EnergyRateConfig = field(metadata={"description": "電價費率配置"})
    demand_rate: DemandRateConfig = field(metadata={"description": "需量費率配置"})

    def _get_day_type(self, dt: datetime) -> Literal["weekday", "saturday", "sunday"]:
        match dt.weekday():
            case 0 | 1 | 2 | 3 | 4:
                return "weekday"
            case 5:
                return "saturday"
            case 6:
                return "sunday"
            case _:
                raise ValueError(f"Invalid weekday: {dt.weekday()}")

    def get_band_type(self, dt: datetime) -> Literal["peak", "shoulder", "off_peak"]:
        return self.time_range.get_band_type(dt, self._is_summer(dt), self._get_day_type(dt))

    def get_energy_rate(self, dt: datetime) -> float:
        band_type = self.get_band_type(dt)
        return self.energy_rate.get_energy_rate(
            self._is_summer(dt), self._get_day_type(dt), band_type
        )

    def get_period_config(self, dt: datetime) -> PeriodConfig:
        return self.time_range.get_period_config(self._is_summer(dt), self._get_day_type(dt))

    @staticmethod
    def create(
        currency: str, setting: dict[str, Any], is_summer: Callable[[datetime], bool]
    ) -> "Tariff":
        return Tariff(
            _is_summer=is_summer,
            name=setting["name"],
            basic_fee=BasicFee.load_config(currency, setting["basic_fee"])
            if setting.get("basic_fee")
            else None,
            time_range=SeasonTimeConfig.load_config(setting["time_range"]),
            energy_rate=EnergyRateConfig.load_config(currency, setting["energy_rate"]),
            demand_rate=DemandRateConfig.load_config(currency, setting["demand_rate"]),
        )


@dataclass(kw_only=True)
class TimeOfUse(AggregateRoot):
    version: str = field(metadata={"description": "版本號"})
    currency: str = field(metadata={"description": "貨幣單位"})
    start_date: date = field(metadata={"description": "開始日期"})
    summer_start: str = field(metadata={"description": "夏季開始日期(%m-%d)"})
    summer_end: str = field(metadata={"description": "夏季結束日期(%m-%d)"})
    summer_start_date: date = field(init=False)
    summer_end_date: date = field(init=False)
    tariffs: list[Tariff] = field(
        default_factory=list, metadata={"description": "電價方案字典，至少需要一個方案"}
    )

    def __post_init__(self):
        self.summer_start_date = datetime.strptime(
            f"{self.start_date.year}-{self.summer_start}", "%Y-%m-%d"
        ).date()
        self.summer_end_date = datetime.strptime(
            f"{self.start_date.year}-{self.summer_end}", "%Y-%m-%d"
        ).date()
        if self.summer_start_date > self.summer_end_date:
            raise ValueError("夏季開始日期不能晚於夏季結束日期")

    def is_summer(self, dt: "datetime") -> bool:
        """判斷日期是否為夏季"""
        dt = (
            dt.replace(tzinfo=ZoneInfo("Asia/Taipei"))
            if dt.tzinfo is None
            else dt.astimezone(ZoneInfo("Asia/Taipei"))
        )
        return (
            self.summer_start_date.month <= dt.month <= self.summer_end_date.month
            and self.summer_start_date.day <= dt.day <= self.summer_end_date.day
        )

    @staticmethod
    def create(
        version: str,
        currency: str,
        start_date: date,
        summer_start: str,
        summer_end: str,
        tariffs: list[dict[str, Any]],
    ) -> "TimeOfUse":
        time_of_use = TimeOfUse(
            version=version,
            currency=currency,
            start_date=start_date,
            summer_start=summer_start,
            summer_end=summer_end,
        )
        time_of_use.tariffs = [
            Tariff.create(currency, tariff, time_of_use.is_summer) for tariff in tariffs
        ]
        return time_of_use


@dataclass(kw_only=True)
class ContractedDemand(Entity):
    effective_date: date = field(metadata={"description": "生效日期"})
    demand_kw: float = field(metadata={"description": "契約需量"})


@dataclass(kw_only=True)
class CarbonEmissionFactor(Entity):
    effective_date: date = field(metadata={"description": "生效日期"})
    factor: float = field(metadata={"description": "排放因子"})


@dataclass(kw_only=True)
class Plant(AggregateRoot):
    name: str = field(metadata={"description": "案場名稱"})
    area_ids: list[GenericUUID] = field(
        default_factory=list, metadata={"description": "區域ID列表"}
    )
    contracted_demands: list[ContractedDemand] = field(
        default_factory=list, metadata={"description": "契約需量列表"}
    )
    carbon_emission_factors: list[CarbonEmissionFactor] = field(
        default_factory=list, metadata={"description": "碳排放因子列表"}
    )

    def create_contracted_demand(self, demand_kw: float, effective_date: date):
        self.contracted_demands.append(
            ContractedDemand(demand_kw=demand_kw, effective_date=effective_date)
        )

    @property
    def current_contracted_demand(self) -> ContractedDemand:
        return max(self.contracted_demands, key=lambda x: x.effective_date)


@dataclass(kw_only=True)
class SensorTag(Entity):
    name: str = field(metadata={"description": "感測標籤名稱"})
    data_type: str | None = field(metadata={"description": "感測標籤屬性名稱"})


@dataclass(kw_only=True)
class Area(AggregateRoot):
    name: str = field(metadata={"description": "區域名稱"})
    sensor_tags: list[SensorTag] = field(
        default_factory=list, metadata={"description": "感測標籤列表"}
    )

    @property
    def energy_cumulative_sensor_tags(self) -> list[SensorTag]:
        return [
            sensor_tag
            for sensor_tag in self.sensor_tags
            if sensor_tag.data_type == "energy_cumulative"
        ]
