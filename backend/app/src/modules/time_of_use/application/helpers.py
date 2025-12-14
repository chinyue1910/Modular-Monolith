from datetime import date, datetime
from typing import Literal

import numpy as np
import pandas as pd
from ..domain.entities import TimeOfUse, Tariff
from ..domain.value_objects import (
    RangeBand,
    PeriodConfig,
    DayTypeConfig,
    EnergyRateSeason,
    EnergyRateDayType,
)
from .utils import now_taipei, day_type_for, expand_ranges


class TariffClock:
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


def regularize_minutely_with_flags(
    df_raw: pd.DataFrame,
    day: date,
    ts_col: str = "timestamp",
    kwh_col: str = "value",
    maximum_interpolation_gap_minutes: int = 30,
    neighbor_padding_minutes: int = 30,
    source_timezone: Literal["UTC", "Asia/Taipei"] = "Asia/Taipei",
    strict_drop: bool = True,
) -> pd.DataFrame:
    """
    回傳: df_min (index=每分鐘), 欄位:
        - kwh_cum: 逐分累積度數
        - src: "exact" | "interp_inner" | "extrap_border" | "assumed"
        - gap_len_min: 該分鐘所在缺口的兩側原始點距離（分）
        - usable_for_demand: 是否可用於需量（含 block / rolling)
    參數:
        - df_raw: 原始資料
        - day: 指定的日期 (date type)
        - maximum_interpolation_gap_minutes: 最大插值間隔 (分鐘)
        - neighbor_padding_minutes: 鄰近填補間隔 (分鐘)
        - source_timezone: 原始資料的時區 ('UTC' 或 'Asia/Taipei')
        - strict_drop: 是否嚴格刪除非指定日期的資料
    """

    # ---------------- 1) 解析時間 / 嚴格清洗 ----------------
    df = df_raw.copy()
    match source_timezone.upper():
        case "UTC":
            # 來源是 UTC，轉成台北當地時間軸（避免切錯 TOU）
            ts = pd.to_datetime(df[ts_col], errors="coerce", utc=True).dt.tz_convert("Asia/Taipei")
        case "ASIA/TAIPEI":
            # 來源是台北當地時間，直接設為當地時間軸
            ts = pd.to_datetime(df[ts_col], errors="coerce", utc=False).dt.tz_localize(
                "Asia/Taipei"
            )
        case _:
            raise ValueError("source_timezone must be either 'UTC' or 'Asia/Taipei' for MVP")

    df[ts_col] = ts
    bad_ts = int(df[ts_col].isna().sum())
    bad_kwh = int(df[kwh_col].isna().sum()) if kwh_col in df.columns else 0

    if strict_drop and (bad_ts > 0 or bad_kwh > 0):
        df = df.dropna(subset=[ts_col, kwh_col])  # pyright: ignore[reportUnknownMemberType]
        if df.empty:
            raise ValueError(
                "All data rows are invalid after dropping bad timestamps or kWh values."
            )
    else:
        df = df.dropna(subset=[ts_col, kwh_col])  # pyright: ignore[reportUnknownMemberType]

    df = df.sort_values(by=ts_col).drop_duplicates(subset=[ts_col], keep="last")
    df[kwh_col] = df[kwh_col].astype(float)

    # ---------------- 2) 當日窗口 ± 邊界鄰點 ----------------
    day_start = pd.Timestamp(
        year=day.year, month=day.month, day=day.day, hour=0, minute=0, second=0, tz="Asia/Taipei"
    )
    day_end = day_start + pd.Timedelta(days=1)

    window_start = day_start - pd.Timedelta(minutes=neighbor_padding_minutes)
    window_end = day_end + pd.Timedelta(minutes=neighbor_padding_minutes)
    df = df[(df[ts_col] >= window_start) & (df[ts_col] < window_end)].copy()

    has_left_neighbor = bool((df[ts_col] < day_start).any())
    has_right_neighbor = bool((df[ts_col] >= day_end).any())

    if df.empty:
        raise ValueError("No data available in the specified day window with neighbor padding.")

    # ---------------- 3) 逐分索引 ----------------
    idx_min = pd.date_range(
        start=day_start, end=day_end, freq="1min", inclusive="left", tz="Asia/Taipei"
    )

    # ---------------- 4) 內插 + 外插 ----------------
    raw = df.set_index(ts_col)[[kwh_col]].astype(float).sort_index()

    # 若原始點只有一側，下面 ffill/bfill 仍會把全日填成常數（屬外插），後面會被標成 extrap/assumed，不參與需量
    union_idx = raw.index.union(idx_min)
    interp = raw.reindex(union_idx).interpolate(method="time").ffill().bfill()

    # 4.5) 保存「單調化前」的逐分序列
    minute_cum_raw = interp.reindex(idx_min)[kwh_col]

    # ---------------- 5) 單調性保障 ----------------
    minute_cum = minute_cum_raw.cummax()

    # ---------------- 6) 標籤 + 缺口長度 + 可用性 ----------------
    is_exact = idx_min.isin(raw.index)

    raw_ts = pd.DatetimeIndex(raw.index).tz_convert("Asia/Taipei").to_numpy(np.int64)
    minute_ts = idx_min.tz_convert("Asia/Taipei").to_numpy(np.int64)
    pos = np.searchsorted(raw_ts, minute_ts, side="right")
    left_idx = pos - 1
    right_idx = pos

    has_left = left_idx >= 0
    has_right = right_idx < len(raw)

    # 確保索引不超出範圍
    left_idx = np.clip(left_idx, 0, len(raw_ts) - 1)
    right_idx = np.clip(right_idx, 0, len(raw_ts) - 1)

    left_dist = np.where(
        has_left, (minute_ts - raw_ts[np.clip(left_idx, 0, len(raw_ts) - 1)]) / 60e9, np.inf
    )
    right_dist = np.where(has_right, (raw_ts[right_idx] - minute_ts) / 60e9, np.inf)
    gap_length = left_dist + right_dist

    src = np.where(
        is_exact,
        "exact",
        np.where(
            has_left & has_right,
            "interp_inner",
            np.where(has_left | has_right, "extrap_outer", "assumed"),
        ),
    )
    src_cat = pd.Categorical(
        src, categories=["exact", "interp_inner", "extrap_outer", "assumed"], ordered=True
    )

    usable_for_demand = (src_cat == "exact") | (
        (src_cat == "interp_inner") & (gap_length <= maximum_interpolation_gap_minutes)
    )

    df_min = pd.DataFrame(
        {
            "kwh_cum": minute_cum.values,
            "src": src_cat,
            "gap_len_min": gap_length,
            "usable_for_demand": usable_for_demand.astype(bool),
        },
        index=idx_min,
    )

    # ---------------- 7) 能量守恆統計（QC） ----------------
    delta_raw = minute_cum_raw.diff().fillna(0.0).astype(float)  # pyright: ignore[reportUnknownMemberType]
    neg_removed = float((-delta_raw[delta_raw < 0]).sum())  # 在單調化前理論上的負差
    delta = minute_cum.diff().fillna(0.0).clip(lower=0.0).astype(float)  # pyright: ignore[reportUnknownMemberType]
    energy_span = float(minute_cum.iloc[-1] - minute_cum.iloc[0])
    balance_err = float(delta.sum() - energy_span)

    df_min.attrs["energy_balance_error_kwh"] = balance_err
    df_min.attrs["neg_removed_kwh"] = neg_removed
    df_min.attrs["bad_ts"] = bad_ts
    df_min.attrs["bad_kwh"] = bad_kwh
    df_min.attrs["has_left_neighbor"] = has_left_neighbor
    df_min.attrs["has_right_neighbor"] = has_right_neighbor

    return df_min


def build_minutely_rate_series(
    clock: TariffClock, index: pd.DatetimeIndex, tariff: Tariff
) -> pd.Series:
    """建立逐分鐘電價序列"""
    if len(index) == 0:
        return pd.Series([], dtype=float, index=index)

    idx_local = index.tz_convert("Asia/Taipei")
    day = idx_local[0].date()
    if any(idx_local.date != day):
        raise ValueError("Index must be within a single day to build minutely rate series.")

    sample_dt = idx_local[0].to_pydatetime()
    season = clock.season_for(sample_dt)
    daytype = clock.resolve_daytype(sample_dt)
    schedule = clock.daily_schedule(tariff, season, daytype)

    rate_per_min = np.zeros(1440, dtype=float)
    for segment in schedule:
        rate = clock.energy_rate(tariff, season, segment.band, daytype_fallback=daytype)
        # 確保 end_min 不超過陣列邊界
        end_idx = min(segment.end_min, 1440)
        rate_per_min[segment.start_min : end_idx] = rate

    mins = idx_local.hour * 60 + idx_local.minute
    # 處理超出範圍的情況
    mins = np.clip(mins, 0, 1439)  # 確保所有索引都在 0-1439 範圍內
    return pd.Series(rate_per_min[mins], index=index)
