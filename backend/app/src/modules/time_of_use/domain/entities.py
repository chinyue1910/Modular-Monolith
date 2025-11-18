from dataclasses import dataclass, field
from datetime import date

from src.seedwork.domain.entities import AggregateRoot, Entity
from src.seedwork.domain.value_objects import GenericUUID

from .value_objects import BasicFee, SeasonTimeConfig, EnergyRateConfig, DemandRateConfig


@dataclass(kw_only=True)
class Tariff(Entity):
    name: str = field(metadata={"description": "電價方案名稱"})
    time_range: SeasonTimeConfig = field(metadata={"description": "時間範圍配置"})
    energy_rate: EnergyRateConfig = field(metadata={"description": "電價費率配置"})
    demand_rate: DemandRateConfig = field(metadata={"description": "需量費率配置"})

    @staticmethod
    def load_config(setting: dict) -> "Tariff":
        return Tariff(
            name=setting["name"],
            time_range=SeasonTimeConfig.load_config(setting["time_range"]),
            energy_rate=EnergyRateConfig.load_config(setting["energy_rate"]),
            demand_rate=DemandRateConfig.load_config(setting["demand_rate"]),
        )


@dataclass(kw_only=True)
class TimeOfUse(AggregateRoot):
    start_date: date = field(metadata={"description": "開始日期"})
    summer_months: list[int] = field(metadata={"description": "夏季月份 (1-12)"})
    basic_fee: BasicFee = field(metadata={"description": "基本費配置"})
    tariffs: list[Tariff] = field(metadata={"description": "電價方案字典，至少需要一個方案"})

    def __post_init__(self):
        if any(month < 1 or month > 12 for month in self.summer_months):
            raise ValueError("Months in summer_months must be between 1 and 12")

        if not self.tariffs:
            raise ValueError("At least one tariff is required")

    @staticmethod
    def load_config(setting: dict) -> "TimeOfUse":
        return TimeOfUse(
            start_date=setting["start_date"],
            summer_months=setting["summer_months"],
            basic_fee=BasicFee.load_config(setting["basic_fee"]),
            tariffs=[Tariff.load_config(tariff) for tariff in setting["tariffs"]],
        )


@dataclass(kw_only=True)
class SensorTag(Entity):
    name: str = field(metadata={"description": "點位名稱"})


@dataclass(kw_only=True)
class Node(AggregateRoot):
    name: str = field(metadata={"description": "節點名稱"})
    sensor_tags: list[SensorTag] = field(default_factory=list, metadata={"description": "節點下的點位列表"})


@dataclass(kw_only=True)
class Plant(AggregateRoot):
    name: str = field(metadata={"description": "案場名稱"})
    node_ids: list[GenericUUID] = field(
        default_factory=list, metadata={"description": "節點ID列表"}
    )
