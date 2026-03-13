from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
from typing import Any, Literal, cast
from collections.abc import Callable

from src.modules.shared.domain.value_objects import Money
from src.seedwork.domain.value_objects import ValueObject


@dataclass(frozen=True)
class BasicFee(ValueObject):
    single: Money = field(metadata={"description": "單相基本費"})
    three_phase: Money = field(metadata={"description": "三相基本費"})

    @staticmethod
    def load_config(currency: str, setting: dict[str, Any]) -> "BasicFee":
        return BasicFee(
            single=Money(amount=setting["single"], currency=currency),
            three_phase=Money(amount=setting["three"], currency=currency),
        )


@dataclass(frozen=True)
class TimeRange(ValueObject):
    start: str = field(metadata={"description": "開始時間(HH:MM)"})
    end: str = field(metadata={"description": "結束時間(HH:MM)"})
    start_time: time = field(init=False)
    end_time: time = field(init=False)

    def __init__(self, start: str, end: str):
        super().__init__()
        object.__setattr__(self, "start_time", datetime.strptime(start, "%H:%M").time())
        object.__setattr__(
            self, "end_time", time.max if end == "24:00" else datetime.strptime(end, "%H:%M").time()
        )

    def is_in_range(self, dt: datetime) -> bool:
        return self.start_time <= dt.time() <= self.end_time

    def get_range_band(self) -> "RangeBand | None": ...

    @staticmethod
    def load_config(setting: dict[str, Any]) -> "TimeRange":
        return TimeRange(start=setting["start"], end=setting["end"])


@dataclass(frozen=True)
class PeriodConfig(ValueObject):
    peak: list[TimeRange] = field(default_factory=list, metadata={"description": "尖峰時段列表"})
    shoulder: list[TimeRange] = field(
        default_factory=list, metadata={"description": "半尖峰時段列表"}
    )
    off_peak: list[TimeRange] = field(
        default_factory=list, metadata={"description": "離峰時段列表"}
    )

    def get_band_type(self, dt: datetime) -> Literal["peak", "shoulder", "off_peak"]:
        if any(time_range.is_in_range(dt) for time_range in self.peak):
            return "peak"
        if any(time_range.is_in_range(dt) for time_range in self.shoulder):
            return "shoulder"
        if any(time_range.is_in_range(dt) for time_range in self.off_peak):
            return "off_peak"
        raise ValueError(f"Invalid datetime: {dt}")

    def expand_ranges(self) -> list["RangeBand"]:
        out: list[RangeBand] = []
        for band, time_ranges in zip(
            ["peak", "shoulder", "off_peak"], [self.peak, self.shoulder, self.off_peak]
        ):
            for time_range in time_ranges:
                if start == end:
                    continue  # 零長度，忽略
                if start < end:
                    out.append(RangeBand(start, end, band))
                else:
                    # 跨午夜
                    out.append(RangeBand(start, 1440, band))
                    out.append(RangeBand(0, end, band))
        # 依開始時間排序（可選）
        out.sort(key=lambda r: (r.start_min, r.end_min))
        return out

    @staticmethod
    def load_config(setting: dict[str, Any]) -> "PeriodConfig":
        return PeriodConfig(
            peak=[TimeRange.load_config(time_range) for time_range in setting.get("peak", [])],
            shoulder=(
                [TimeRange.load_config(time_range) for time_range in setting.get("shoulder", [])]
            ),
            off_peak=[
                TimeRange.load_config(time_range) for time_range in setting.get("off_peak", [])
            ],
        )


@dataclass(frozen=True)
class DayTypeConfig(ValueObject):
    weekday: PeriodConfig = field(metadata={"description": "平日時段配置"})
    saturday: PeriodConfig = field(metadata={"description": "星期六時段配置"})
    sunday: PeriodConfig = field(metadata={"description": "星期日時段配置"})

    def get_period_config(
        self,
        dt: datetime,
        get_day_type: Callable[[datetime], Literal["weekday", "saturday", "sunday"]],
    ) -> PeriodConfig:
        return cast(PeriodConfig, getattr(self, get_day_type(dt)))

    def get_band_type(
        self,
        dt: datetime,
        get_day_type: Callable[[datetime], Literal["weekday", "saturday", "sunday"]],
    ) -> Literal["peak", "shoulder", "off_peak"]:
        return self.get_period_config(dt, get_day_type).get_band_type(dt)

    @staticmethod
    def load_config(setting: dict[str, Any]) -> "DayTypeConfig":
        return DayTypeConfig(
            weekday=PeriodConfig.load_config(setting["weekday"]),
            saturday=PeriodConfig.load_config(setting["saturday"]),
            sunday=PeriodConfig(
                peak=[],
                shoulder=[],
                off_peak=[TimeRange(start=time.min, end=time.max)],
            ),
        )


@dataclass(frozen=True)
class SeasonTimeConfig(ValueObject):
    summer: DayTypeConfig = field(metadata={"description": "夏季時段配置"})
    non_summer: DayTypeConfig = field(metadata={"description": "非夏季時段配置"})

    def get_period_config(
        self,
        dt: datetime,
        is_summer: bool,
        get_day_type: Callable[[datetime], Literal["weekday", "saturday", "sunday"]],
    ) -> PeriodConfig:
        return (
            self.summer.get_period_config(dt, get_day_type)
            if is_summer
            else self.non_summer.get_period_config(dt, get_day_type)
        )

    def get_band_type(
        self,
        dt: datetime,
        is_summer: bool,
        get_day_type: Callable[[datetime], Literal["weekday", "saturday", "sunday"]],
    ) -> Literal["peak", "shoulder", "off_peak"]:
        return (
            self.summer.get_band_type(dt, get_day_type)
            if is_summer
            else self.non_summer.get_band_type(dt, get_day_type)
        )

    @staticmethod
    def load_config(setting: dict[str, Any]) -> "SeasonTimeConfig":
        return SeasonTimeConfig(
            summer=DayTypeConfig.load_config(setting["summer"]),
            non_summer=DayTypeConfig.load_config(setting["non_summer"]),
        )


@dataclass(frozen=True)
class EnergyRateDayType(ValueObject):
    peak: Money = field(metadata={"description": "尖峰電價/kwh"})
    shoulder: Money = field(metadata={"description": "半尖峰電價/kwh"})
    off_peak: Money = field(metadata={"description": "離峰電價/kwh"})

    def get_energy_rate(self, band_type: Literal["peak", "shoulder", "off_peak"]) -> Money:
        return getattr(self, band_type)

    @staticmethod
    def load_config(currency: str, setting: dict[str, Any]) -> "EnergyRateDayType":
        return EnergyRateDayType(
            peak=Money(amount=setting["peak"], currency=currency),
            shoulder=Money(amount=setting["shoulder"], currency=currency),
            off_peak=Money(amount=setting["off_peak"], currency=currency),
        )


@dataclass(frozen=True)
class EnergyRateSeason(ValueObject):
    weekday: EnergyRateDayType = field(metadata={"description": "平日電價配置"})
    saturday: EnergyRateDayType = field(metadata={"description": "星期六電價配置"})
    sunday: EnergyRateDayType = field(metadata={"description": "星期日電價配置"})

    def get_energy_rate(
        self,
        day_type: Literal["weekday", "saturday", "sunday"],
        band_type: Literal["peak", "shoulder", "off_peak"],
    ) -> Money:
        energy_rate_day_type = cast(EnergyRateDayType, getattr(self, day_type))
        return energy_rate_day_type.get_energy_rate(band_type)

    @staticmethod
    def load_config(currency: str, setting: dict[str, Any]) -> "EnergyRateSeason":
        return EnergyRateSeason(
            weekday=EnergyRateDayType.load_config(currency, setting["weekday"]),
            saturday=EnergyRateDayType.load_config(currency, setting["saturday"]),
            sunday=EnergyRateDayType(
                peak=Money(amount=setting["sunday"]["peak"], currency=currency),
                shoulder=Money(amount=setting["sunday"]["shoulder"], currency=currency),
                off_peak=Money(amount=setting["sunday"]["off_peak"], currency=currency),
            ),
        )


@dataclass(frozen=True)
class EnergyRateConfig(ValueObject):
    summer: EnergyRateSeason = field(metadata={"description": "夏季電價配置"})
    non_summer: EnergyRateSeason = field(metadata={"description": "非夏季電價配置"})

    def get_energy_rate(
        self,
        is_summer: bool,
        day_type: Literal["weekday", "saturday", "sunday"],
        band_type: Literal["peak", "shoulder", "off_peak"],
    ) -> float:
        return (
            self.summer.get_energy_rate(day_type, band_type)
            if is_summer
            else self.non_summer.get_energy_rate(day_type, band_type)
        ).amount

    @staticmethod
    def load_config(currency: str, setting: dict[str, Any]) -> "EnergyRateConfig":
        return EnergyRateConfig(
            summer=EnergyRateSeason.load_config(currency, setting["summer"]),
            non_summer=EnergyRateSeason.load_config(currency, setting["non_summer"]),
        )


@dataclass(frozen=True)
class DemandRateSeason(ValueObject):
    contract: Money = field(metadata={"description": "契約需量電價/kW"})

    @staticmethod
    def load_config(currency: str, setting: dict[str, Any]) -> "DemandRateSeason":
        return DemandRateSeason(contract=Money(amount=setting["contract"], currency=currency))


@dataclass(frozen=True)
class DemandRateConfig(ValueObject):
    summer: DemandRateSeason = field(metadata={"description": "夏季需量費率配置"})
    non_summer: DemandRateSeason = field(metadata={"description": "非夏季需量費率配置"})

    @staticmethod
    def load_config(currency: str, setting: dict[str, Any]) -> "DemandRateConfig":
        return DemandRateConfig(
            summer=DemandRateSeason.load_config(currency, setting["summer"]),
            non_summer=DemandRateSeason.load_config(currency, setting["non_summer"]),
        )


@dataclass(frozen=True)
class RangeBand(ValueObject):
    start_min: int = field(metadata={"description": "範圍起始值 (含)"})
    end_min: int = field(metadata={"description": "範圍結束值 (不含)"})
    band: Literal["peak", "shoulder", "off_peak"] = field(metadata={"description": "時段類型"})
