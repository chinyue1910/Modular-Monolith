from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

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
    def load_config(currency: str, setting: dict[str, Any]) -> "Tariff":
        return Tariff(
            id=GenericUUID(setting["id"]),
            name=setting["name"],
            time_range=SeasonTimeConfig.load_config(setting["time_range"]),
            energy_rate=EnergyRateConfig.load_config(currency, setting["energy_rate"]),
            demand_rate=DemandRateConfig.load_config(currency, setting["demand_rate"]),
        )


@dataclass(kw_only=True)
class TimeOfUse(AggregateRoot):
    version: str = field(metadata={"description": "版本號"})
    currency: str = field(metadata={"description": "貨幣單位"})
    start_date: date = field(metadata={"description": "開始日期"})
    summer_start: date = field(metadata={"description": "夏季開始日期"})
    summer_end: date = field(metadata={"description": "夏季結束日期"})
    basic_fee: BasicFee = field(metadata={"description": "基本費配置"})
    tariffs: list[Tariff] = field(metadata={"description": "電價方案字典，至少需要一個方案"})

    def __post_init__(self):
        if not self.tariffs:
            raise ValueError("At least one tariff is required")

        if self.summer_start > self.summer_end:
            raise ValueError("夏季開始日期不能晚於夏季結束日期")

    def is_summer(self, datetime: datetime) -> bool:
        return self.summer_start <= datetime.date() <= self.summer_end

    @staticmethod
    def create(
        version: str,
        currency: str,
        start_date: date,
        summer_start: date,
        summer_end: date,
        config: dict[str, Any],
    ) -> "TimeOfUse":
        return TimeOfUse(
            version=version,
            currency=currency,
            start_date=start_date,
            summer_start=summer_start,
            summer_end=summer_end,
            basic_fee=BasicFee.load_config(currency, config["basic_fee"]),
            tariffs=[Tariff.load_config(currency, tariff) for tariff in config["tariffs"]],
        )


@dataclass(kw_only=True)
class ContractedDemand(Entity):
    effective_date: date = field(metadata={"description": "生效日期"})
    value: float = field(metadata={"description": "契約需量"})


@dataclass(kw_only=True)
class Plant(AggregateRoot):
    name: str = field(metadata={"description": "案場名稱"})
    area_ids: list[GenericUUID] = field(
        default_factory=list, metadata={"description": "區域ID列表"}
    )
    contracted_demands: list[ContractedDemand] = field(
        default_factory=list, metadata={"description": "契約需量列表"}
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
