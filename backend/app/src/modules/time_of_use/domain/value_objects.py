from src.modules.shared.domain.value_objects import Money
from src.seedwork.domain.value_objects import ValueObject
from dataclasses import dataclass, field
from datetime import time, datetime
from enum import StrEnum


class BandType(StrEnum):
    PEAK = "peak"
    SHOULDER = "shoulder"
    OFF_PEAK = "off_peak"


@dataclass(frozen=True)
class BasicFee(ValueObject):
    single: Money = field(metadata={"description": "單相基本費"})
    three_phase: Money = field(metadata={"description": "三相基本費"})

    @staticmethod
    def load_config(setting: dict) -> "BasicFee":
        return BasicFee(
            single=Money(
                amount=setting["single"]["amount"], currency=setting["single"]["currency"]
            ),
            three_phase=Money(
                amount=setting["three_phase"]["amount"],
                currency=setting["three_phase"]["currency"],
            ),
        )


@dataclass(frozen=True)
class TimeRange(ValueObject):
    start: time = field(metadata={"description": "開始時間"})
    end: time = field(metadata={"description": "結束時間"})

    @staticmethod
    def load_config(setting: dict) -> "TimeRange":
        return TimeRange(
            start=time.fromisoformat(setting["start"]),
            end=time.fromisoformat(setting["end"]),
        )


@dataclass(frozen=True)
class PeriodConfig(ValueObject):
    peak: list[TimeRange] = field(default_factory=list, metadata={"description": "尖峰時段列表"})
    shoulder: list[TimeRange] = field(
        default_factory=list, metadata={"description": "半尖峰時段列表"}
    )
    off_peak: list[TimeRange] = field(
        default_factory=list, metadata={"description": "離峰時段列表"}
    )

    @staticmethod
    def load_config(setting: dict) -> "PeriodConfig":
        return PeriodConfig(
            peak=[TimeRange.load_config(time_range) for time_range in setting["peak"]],
            shoulder=[TimeRange.load_config(time_range) for time_range in setting["shoulder"]],
            off_peak=[TimeRange.load_config(time_range) for time_range in setting["off_peak"]],
        )


@dataclass(frozen=True)
class DayTypeConfig(ValueObject):
    weekday: PeriodConfig = field(metadata={"description": "平日時段配置"})
    saturday: PeriodConfig = field(metadata={"description": "星期六時段配置"})

    @staticmethod
    def load_config(setting: dict) -> "DayTypeConfig":
        return DayTypeConfig(
            weekday=PeriodConfig.load_config(setting["weekday"]),
            saturday=PeriodConfig.load_config(setting["saturday"]),
        )


@dataclass(frozen=True)
class SeasonTimeConfig(ValueObject):
    summer: DayTypeConfig = field(metadata={"description": "夏季時段配置"})
    non_summer: DayTypeConfig = field(metadata={"description": "非夏季時段配置"})

    @staticmethod
    def load_config(setting: dict) -> "SeasonTimeConfig":
        return SeasonTimeConfig(
            summer=DayTypeConfig.load_config(setting["summer"]),
            non_summer=DayTypeConfig.load_config(setting["non_summer"]),
        )


@dataclass(frozen=True)
class EnergyRateDayType(ValueObject):
    peak: Money = field(metadata={"description": "尖峰電價/kwh"})
    shoulder: Money = field(metadata={"description": "半尖峰電價/kwh"})
    off_peak: Money = field(metadata={"description": "離峰電價/kwh"})

    @staticmethod
    def load_config(setting: dict) -> "EnergyRateDayType":
        return EnergyRateDayType(
            peak=Money(amount=setting["peak"]["amount"], currency=setting["peak"]["currency"]),
            shoulder=Money(
                amount=setting["shoulder"]["amount"], currency=setting["shoulder"]["currency"]
            ),
            off_peak=Money(
                amount=setting["off_peak"]["amount"], currency=setting["off_peak"]["currency"]
            ),
        )


@dataclass(frozen=True)
class EnergyRateSeason(ValueObject):
    weekday: EnergyRateDayType = field(metadata={"description": "平日電價配置"})
    saturday: EnergyRateDayType = field(metadata={"description": "星期六電價配置"})

    @staticmethod
    def load_config(setting: dict) -> "EnergyRateSeason":
        return EnergyRateSeason(
            weekday=EnergyRateDayType.load_config(setting["weekday"]),
            saturday=EnergyRateDayType.load_config(setting["saturday"]),
        )


@dataclass(frozen=True)
class EnergyRateConfig(ValueObject):
    summer: EnergyRateSeason = field(metadata={"description": "夏季電價配置"})
    non_summer: EnergyRateSeason = field(metadata={"description": "非夏季電價配置"})

    @staticmethod
    def load_config(setting: dict) -> "EnergyRateConfig":
        return EnergyRateConfig(
            summer=EnergyRateSeason.load_config(setting["summer"]),
            non_summer=EnergyRateSeason.load_config(setting["non_summer"]),
        )


@dataclass(frozen=True)
class DemandRateSeason(ValueObject):
    contract: Money = field(metadata={"description": "契約需量電價/kW"})

    @staticmethod
    def load_config(setting: dict) -> "DemandRateSeason":
        return DemandRateSeason(
            contract=Money(
                amount=setting["contract"]["amount"], currency=setting["contract"]["currency"]
            )
        )


@dataclass(frozen=True)
class DemandRateConfig(ValueObject):
    summer: DemandRateSeason = field(metadata={"description": "夏季需量費率配置"})
    non_summer: DemandRateSeason = field(metadata={"description": "非夏季需量費率配置"})

    @staticmethod
    def load_config(setting: dict) -> "DemandRateConfig":
        return DemandRateConfig(
            summer=DemandRateSeason.load_config(setting["summer"]),
            non_summer=DemandRateSeason.load_config(setting["non_summer"]),
        )


@dataclass(frozen=True)
class EnergyCumulativeDataPoint(ValueObject):
    timestamp: datetime = field(metadata={"description": "累積用電量時間點"})
    value: float = field(metadata={"description": "累積用電量值"})


@dataclass(frozen=True)
class RangeBand(ValueObject):
    start_min: int = field(metadata={"description": "範圍起始值 (含)"})
    end_min: int = field(metadata={"description": "範圍結束值 (不含)"})
    band: BandType = field(metadata={"description": "時段類型"})
