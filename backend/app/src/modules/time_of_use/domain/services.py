from datetime import datetime
from typing import Literal

from src.seedwork.domain.exceptions import EntityNotFoundException
from src.seedwork.domain.services import DomainService
from src.seedwork.domain.value_objects import GenericUUID

from ..utils import day_type_for, expand_ranges, now_taipei
from .entities import Plant, Tariff, TimeOfUse
from .repositories import PlantRepository
from .rules import PlantMustBeAccessibleByCurrentUserRule
from .value_objects import (
    DayTypeConfig,
    EnergyRateDayType,
    EnergyRateSeason,
    PeriodConfig,
    RangeBand,
)


class AccessPolicyService(DomainService):
    def __init__(self, plant_repository: PlantRepository):
        self._plant_repository: PlantRepository = plant_repository

    async def can_access_plant(self, plant_id: GenericUUID, current_user_id: GenericUUID) -> Plant:
        plants = await self._plant_repository.get_by_user_id(current_user_id)
        self.check_rule(
            PlantMustBeAccessibleByCurrentUserRule(
                plant_id=plant_id,
                plant_ids=[plant.id for plant in plants],
            )
        )

        plant = next((plant for plant in plants if plant.id == plant_id), None)
        if not plant:
            raise EntityNotFoundException(
                self._plant_repository.__class__.__name__, entity_id=plant_id
            )

        return plant


class TariffClockService(DomainService):
    """電價時間判定工具"""

    def __init__(
        self,
        time_of_use: TimeOfUse,
        sunday_policy: Literal["weekday", "saturday", "offpeak_all_day"] = "saturday",
    ):
        self.time_of_use: TimeOfUse = time_of_use
        self.sunday_policy: Literal["weekday", "saturday", "offpeak_all_day"] = sunday_policy

    def season_for(self, dt: datetime) -> Literal["summer", "non_summer"]:
        dt = now_taipei(dt)
        return "summer" if self.time_of_use.is_summer(dt) else "non_summer"

    def resolve_daytype(self, dt: datetime) -> Literal["weekday", "saturday", "sunday"]:
        wd = day_type_for(dt)
        if wd == "sunday":
            match self.sunday_policy:
                case "saturday":
                    return "saturday"
                case "weekday":
                    return "weekday"
                case _:
                    return "sunday"
        return wd

    def classify(
        self,
        dt: datetime,
        tariff: Tariff,
        season: Literal["summer", "non_summer"] | None = None,
    ) -> tuple[Literal["peak", "shoulder", "off_peak"], float]:
        """回傳 (時段類別, 單價)"""
        if not any(tariff.id == t.id for t in self.time_of_use.tariffs):
            raise ValueError("Tariff not found in TimeOfUse configuration.")

        dt = now_taipei(dt)
        season = season or self.season_for(dt)
        daytype = self.resolve_daytype(dt)

        # day key 可能沒有（例如 sunday）
        if daytype == "sunday" and self.sunday_policy == "offpeak_all_day":
            return "off_peak", self.energy_rate(
                tariff, season, "off_peak", daytype_fallback="saturday"
            )

        dcfg: DayTypeConfig | None = None
        match season:
            case "summer":
                dcfg = tariff.time_range.summer
            case "non_summer":
                dcfg = tariff.time_range.non_summer

        pcfg: PeriodConfig | None = None
        match daytype:
            case "weekday":
                pcfg = dcfg.weekday
            case "saturday":
                pcfg = dcfg.saturday
            case "sunday":
                pass

        if pcfg is None:
            fallback: Literal["saturday", "weekday"] = (
                "saturday"
                if (daytype == "sunday" and self.sunday_policy == "saturday")
                else "weekday"
            )
            pcfg = getattr(dcfg, fallback, None)
            if pcfg is None:
                raise ValueError(f"No period config found for daytype '{daytype}'.")

        ranges = expand_ranges(
            {
                "peak": pcfg.peak,
                "shoulder": pcfg.shoulder,
                "off_peak": pcfg.off_peak,
            }
        )

        tmin = dt.hour * 60 + dt.minute
        band: Literal["peak", "shoulder", "off_peak"] | None = None
        for r in ranges:
            if r.start_min <= tmin < r.end_min or (r.end_min == 1440 and tmin == 1440):
                band = r.band
                break

        # 若區間沒有覆蓋到（組態破洞），保守回 offpeak
        band = band or "off_peak"
        rate = self.energy_rate(tariff, season, band, daytype_fallback=daytype)
        return band, rate

    def energy_rate(
        self,
        tariff: Tariff,
        season: Literal["summer", "non_summer"],
        band: Literal["peak", "shoulder", "off_peak"],
        daytype_fallback: Literal["weekday", "saturday", "sunday"] = "weekday",
    ) -> float:
        if not any(tariff.id == t.id for t in self.time_of_use.tariffs):
            raise ValueError("Tariff not found in TimeOfUse configuration.")

        ers: EnergyRateSeason | None = None
        match season:
            case "summer":
                ers = tariff.energy_rate.summer

            case "non_summer":
                ers = tariff.energy_rate.non_summer

        erd: EnergyRateDayType | None = None
        match "weekday" if daytype_fallback == "weekday" else "saturday":
            case "weekday":
                erd = ers.weekday
            case "saturday":
                erd = ers.saturday

        match band:
            case "peak":
                return erd.peak.amount
            case "shoulder":
                return erd.shoulder.amount
            case "off_peak":
                return erd.off_peak.amount

    def daily_schedule(
        self,
        tariff: Tariff,
        season: Literal["summer", "non_summer"],
        daytype: Literal["weekday", "saturday", "sunday"],
    ) -> list[RangeBand]:
        if not any(tariff.id == t.id for t in self.time_of_use.tariffs):
            raise ValueError("Tariff not found in TimeOfUse configuration.")

        if daytype == "sunday" and self.sunday_policy == "offpeak_all_day":
            return [RangeBand(start_min=0, end_min=1440, band="off_peak")]

        dcfg: DayTypeConfig | None = None
        match season:
            case "summer":
                dcfg = tariff.time_range.summer

            case "non_summer":
                dcfg = tariff.time_range.non_summer

        pcfg: PeriodConfig | None = None
        match daytype:
            case "weekday":
                pcfg = dcfg.weekday
            case "saturday":
                pcfg = dcfg.saturday
            case "sunday":
                pass

        if pcfg is None:
            fallback: Literal["saturday", "weekday"] = (
                "saturday"
                if (daytype == "sunday" and self.sunday_policy == "saturday")
                else "weekday"
            )
            pcfg = getattr(dcfg, fallback, None)
            if pcfg is None:
                raise ValueError(f"No period config found for daytype '{daytype}'.")

        return expand_ranges(
            {
                "peak": pcfg.peak,
                "shoulder": pcfg.shoulder,
                "off_peak": pcfg.off_peak,
            }
        )
