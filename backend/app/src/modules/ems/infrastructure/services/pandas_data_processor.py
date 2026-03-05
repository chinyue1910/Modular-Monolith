from datetime import date, datetime, timedelta
from typing import Literal, override

import numpy as np
import pandas as pd
from sqlalchemy import func, select, or_
from sqlalchemy.orm import Session

from src.modules.iot_infra.infrastructure.models import TimeSeries as TimeSeriesModel
from src.seedwork.domain.value_objects import GenericUUID

from ...application.services import ConsumptionDataProcessor
from ...domain.entities import Tariff
from ...domain.services import TariffClockService


class PandasDataProcessor(ConsumptionDataProcessor):
    def __init__(self, session: Session):
        self._session: Session = session

    @override
    async def get_minute_data_by_sensor_tags(
        self, sensor_tag_ids: list[GenericUUID], dates: list[date]
    ) -> pd.DataFrame:
        stmt = select(TimeSeriesModel).where(
            TimeSeriesModel.sensor_tag_id.in_(sensor_tag_ids),
            or_(
                *(
                    TimeSeriesModel.timestamp.between(
                        datetime.combine(date, datetime.min.time()) - timedelta(minutes=30),
                        datetime.combine(date, datetime.max.time()) + timedelta(minutes=30),
                    )
                    for date in dates
                )
            ),
        )
        time_series = self._session.scalars(stmt).all()

        return pd.DataFrame(time_series).groupby("timestamp")["value"].sum().reset_index()  # pyright: ignore[reportUnknownMemberType]

    @override
    def regularize_minutely_with_flags(
        self,
        df_raw: pd.DataFrame,
        start_date: date,
        end_date: date,
        ts_col: str = "timestamp",
        kwh_col: str = "value",
        maximum_interpolation_gap_minutes: int = 30,
        neighbor_padding_minutes: int = 30,
        source_timezone: Literal["UTC", "Asia/Taipei"] = "Asia/Taipei",
        strict_drop: bool = True,
    ) -> pd.DataFrame:
        # ---------------- 1) 解析時間 / 嚴格清洗 ----------------
        df = df_raw.copy()
        match source_timezone.upper():
            case "UTC":
                # 來源是 UTC，轉成台北當地時間軸（避免切錯 TOU）
                df[ts_col] = pd.to_datetime(df[ts_col], errors="coerce", utc=True).dt.tz_convert(
                    "Asia/Taipei"
                )
            case "ASIA/TAIPEI":
                # 來源是台北當地時間，直接設為當地時間軸
                df[ts_col] = pd.to_datetime(df[ts_col], errors="coerce", utc=False).dt.tz_localize(
                    "Asia/Taipei"
                )
            case _:
                raise ValueError("source_timezone must be either 'UTC' or 'Asia/Taipei' for MVP")

        bad_ts = int(df[ts_col].isna().sum())
        bad_kwh = int(df[kwh_col].isna().sum())

        df = df.dropna(subset=[ts_col, kwh_col])  # pyright: ignore[reportUnknownMemberType]
        if strict_drop and (bad_ts > 0 or bad_kwh > 0) and df.empty:
            raise ValueError(
                "All data rows are invalid after dropping bad timestamps or kWh values."
            )

        df = df.sort_values(by=ts_col).drop_duplicates(subset=ts_col, keep="last")
        df[kwh_col] = df[kwh_col].astype(float)

        # ---------------- 2) 當日窗口 ± 邊界鄰點 ----------------
        day_start = pd.Timestamp(
            year=start_date.year,
            month=start_date.month,
            day=start_date.day,
            hour=0,
            minute=0,
            second=0,
            tz="Asia/Taipei",
        )
        day_end = pd.Timestamp(
            year=end_date.year,
            month=end_date.month,
            day=end_date.day,
            hour=0,
            minute=0,
            second=0,
            tz="Asia/Taipei",
        ) + pd.Timedelta(days=1)

        window_start = day_start - pd.Timedelta(minutes=neighbor_padding_minutes)
        window_end = day_end + pd.Timedelta(minutes=neighbor_padding_minutes)
        df = df[(df[ts_col] >= window_start) & (df[ts_col] < window_end)].copy()
        if df.empty:
            raise ValueError("No data available in the specified day window with neighbor padding.")

        has_left_neighbor = bool((df[ts_col] < day_start).any())
        has_right_neighbor = bool((df[ts_col] >= day_end).any())

        # ---------------- 3) 逐分索引 ----------------
        idx_min_calc = pd.date_range(
            start=day_start, end=day_end, freq="1min", inclusive="both", tz="Asia/Taipei"
        )

        idx_min = idx_min_calc[:-1]

        # ---------------- 4) 內插 + 外插 ----------------
        raw = df.set_index(ts_col)[[kwh_col]].astype(float).sort_index()

        # 若原始點只有一側，下面 ffill/bfill 仍會把全日填成常數（屬外插），後面會被標成 extrap/assumed，不參與需量
        union_idx = raw.index.union(idx_min_calc)
        interp = raw.reindex(union_idx).interpolate(method="time").ffill().bfill()

        # 4.5) 保存「單調化前」的逐分序列
        minute_cum_raw_calc = interp.reindex(idx_min_calc)[kwh_col]

        # ---------------- 5) 單調性保障 ----------------
        minute_cum_calc = minute_cum_raw_calc.cummax()

        minute_usage_calc = minute_cum_calc.shift(-1) - minute_cum_calc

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
                "kwh_cum": minute_cum_calc[:-1].values,
                "kwh_usage": minute_usage_calc[:-1].values,
                "src": src_cat,
                "gap_len_min": gap_length,
                "usable_for_demand": usable_for_demand.astype(bool),
            },
            index=idx_min,
        )

        # ---------------- 7) 能量守恆統計（QC） ----------------
        delta_raw = minute_cum_raw_calc[:-1].diff().fillna(0.0).astype(float)  # pyright: ignore[reportUnknownMemberType]
        neg_removed = float((-delta_raw[delta_raw < 0]).sum())  # 在單調化前理論上的負差
        delta = minute_cum_raw_calc[:-1].diff().fillna(0.0).clip(lower=0.0).astype(float)  # pyright: ignore[reportUnknownMemberType]
        energy_span = float(minute_cum_raw_calc.iloc[-1] - minute_cum_raw_calc.iloc[0])
        balance_err = float(delta.sum() - energy_span)

        df_min.attrs["energy_balance_error_kwh"] = balance_err
        df_min.attrs["neg_removed_kwh"] = neg_removed
        df_min.attrs["bad_ts"] = bad_ts
        df_min.attrs["bad_kwh"] = bad_kwh
        df_min.attrs["has_left_neighbor"] = has_left_neighbor
        df_min.attrs["has_right_neighbor"] = has_right_neighbor

        return df_min

    @override
    def build_minutely_rate_series(
        self, clock: TariffClockService, index: pd.DatetimeIndex, tariff: Tariff
    ) -> pd.Series:
        """建立逐分鐘電價序列（支援跨越多天的 index）"""
        if len(index) == 0:
            return pd.Series([], dtype=float, index=index)

        idx_local = index.tz_convert("Asia/Taipei")
        distinct_days = idx_local.normalize().sort_values().unique()

        rate_per_timestamp = np.zeros(distinct_days.size * 1440, dtype=float)
        for day_idx, day_ts in enumerate(distinct_days):
            sample_dt = day_ts.to_pydatetime()
            season = clock.season_for(sample_dt)
            daytype = clock.resolve_daytype(sample_dt)
            schedule = clock.daily_schedule(tariff, season, daytype)

            for segment in schedule:
                rate = clock.energy_rate(tariff, season, segment.band, daytype_fallback=daytype)
                end_idx = min(segment.end_min, 1440)
                rate_per_timestamp[
                    day_idx * 1440 + segment.start_min : day_idx * 1440 + end_idx
                ] = rate

        # 將每個分鐘映射到對應日期的電價（加上日期偏移量）
        day_indices = np.searchsorted(distinct_days, idx_local.normalize())
        mins = idx_local.hour * 60 + idx_local.minute
        flat_idx = day_indices * 1440 + mins

        return pd.Series(rate_per_timestamp[flat_idx], index=index)
