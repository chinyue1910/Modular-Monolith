from abc import ABC, abstractmethod
from datetime import date
from typing import Literal

import pandas as pd

from src.seedwork.domain.value_objects import GenericUUID

from ...domain.entities import Tariff
from ...domain.services import TariffClockService


class ConsumptionDataProcessor(ABC):
    @abstractmethod
    async def get_minute_data_by_sensor_tags(
        self, sensor_tag_ids: list[GenericUUID], dates: list[date]
    ) -> pd.DataFrame:
        """
        取得多個 SensorTag 在指定日期的逐分鐘累積度數
        """
        raise NotImplementedError()

    @abstractmethod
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
        """
        回傳: df_min (index=每分鐘), 欄位:
            - kwh_cum: 逐分累積度數
            - src: "exact" | "interp_inner" | "extrap_border" | "assumed"
            - gap_len_min: 該分鐘所在缺口的兩側原始點距離（分）
            - usable_for_demand: 是否可用於需量（含 block / rolling)
        參數:
            - df_raw: 原始資料
            - start_date: 指定的開始日期 (date type)
            - end_date: 指定的結束日期 (date type)
            - maximum_interpolation_gap_minutes: 最大插值間隔 (分鐘)
            - neighbor_padding_minutes: 鄰近填補間隔 (分鐘)
            - source_timezone: 原始資料的時區 ('UTC' 或 'Asia/Taipei')
            - strict_drop: 是否嚴格刪除非指定日期的資料
        """
        raise NotImplementedError()

    @abstractmethod
    def build_minutely_rate_series(
        self, clock: TariffClockService, index: pd.DatetimeIndex, tariff: Tariff
    ) -> pd.Series:
        """建立逐分鐘電價序列"""
        raise NotImplementedError()
