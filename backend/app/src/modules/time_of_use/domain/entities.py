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
    summer_start: date = field(metadata={"description": "夏季開始日期"})
    summer_end: date = field(metadata={"description": "夏季結束日期"})
    basic_fee: BasicFee = field(metadata={"description": "基本費配置"})
    tariffs: list[Tariff] = field(metadata={"description": "電價方案字典，至少需要一個方案"})

    def __post_init__(self):
        if not self.tariffs:
            raise ValueError("At least one tariff is required")

    @staticmethod
    def load_config(setting: dict) -> "TimeOfUse":
        return TimeOfUse(
            start_date=setting["start_date"],
            summer_start=setting["summer_start"],
            summer_end=setting["summer_end"],
            basic_fee=BasicFee.load_config(setting["basic_fee"]),
            tariffs=[Tariff.load_config(tariff) for tariff in setting["tariffs"]],
        )


@dataclass(kw_only=True)
class Plant(AggregateRoot):
    name: str = field(metadata={"description": "案場名稱"})
    node_ids: list[GenericUUID] = field(
        default_factory=list, metadata={"description": "節點ID列表"}
    )
