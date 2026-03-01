from dataclasses import dataclass, field
from datetime import date, datetime
from math import isnan
from typing import Literal

import pandas as pd

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import SensorTagRepository
from ...domain.services import AccessPolicyService
from ..dtos import SensorTagRawDataDto

# group_type 對應 pandas resample 頻率
_GROUP_TYPE_FREQ: dict[str, str] = {
    "minutes": "min",
    "quarters": "15min",
    "hours": "h",
    "days": "D",
}

# stat_type 對應 pandas 聚合方法
_STAT_TYPE_AGG: dict[str, str] = {
    "latest": "last",
    "oldest": "first",
    "max": "max",
    "min": "min",
    "avg": "mean",
}


@dataclass
class GetSensorTagRawDataQuery(Query[list[SensorTagRawDataDto]]):
    sensor_tag_id: GenericUUID = field(metadata={"description": "感測器ID"})
    start: date = field(metadata={"description": "開始日期"})
    end: date = field(metadata={"description": "結束日期"})
    start_datetime: datetime = field(init=False, metadata={"description": "開始時間"})
    end_datetime: datetime = field(init=False, metadata={"description": "結束時間"})
    group_type: Literal["minutes", "quarters", "hours", "days"] = field(
        default="minutes", metadata={"description": "分組類型"}
    )
    stat_type: Literal["latest", "max", "min", "avg", "oldest"] = field(
        default="latest", metadata={"description": "統計類型"}
    )

    def __post_init__(self):
        self.start_datetime = datetime.combine(self.start, datetime.min.time())
        self.end_datetime = datetime.combine(self.end, datetime.max.time())

        match self.group_type:
            case "minutes" | "quarters":
                if self.start != self.end:
                    raise ApplicationException("start and end must be the same day")
            case "days":
                if self.start == self.end:
                    raise ApplicationException("start and end must be different days")
            case _:
                pass


@iot_infra_module.register_handler(GetSensorTagRawDataQuery)
async def get_sensor_tag_raw_data(
    query: GetSensorTagRawDataQuery,
    sensor_tag_repository: SensorTagRepository,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
) -> list[SensorTagRawDataDto]:
    _ = await access_policy_service.can_access_sensor_tag(
        sensor_tag_id=query.sensor_tag_id, current_user_id=current_user.id
    )

    time_series = await sensor_tag_repository.get_latest_values(
        [query.sensor_tag_id], query.start_datetime, query.end_datetime
    )

    raw_data = time_series[query.sensor_tag_id]

    # 建立以時間為索引的 Series，並過濾 None 值
    series = pd.Series(raw_data, dtype="float64").dropna().sort_index()

    # 產生完整時間區間索引
    freq = _GROUP_TYPE_FREQ[query.group_type]
    full_index = pd.date_range(start=query.start_datetime, end=query.end_datetime, freq=freq)

    if series.empty:
        return [
            SensorTagRawDataDto(
                timestamp=pd.Timestamp(timestamp).to_pydatetime(),
                value=None,
            )
            for timestamp in full_index
        ]

    # 依 group_type resample，再依 stat_type 彙總
    grouped = series.resample(freq).agg(_STAT_TYPE_AGG[query.stat_type])

    # 以完整時間區間 reindex，缺失的時間點預設為 NaN
    grouped = grouped.reindex(full_index).sort_index()

    return [
        SensorTagRawDataDto(
            timestamp=pd.Timestamp(timestamp).to_pydatetime(),  # pyright: ignore[reportArgumentType]
            value=None if isnan(float(value)) else float(value),  # pyright: ignore[reportArgumentType]
        )
        for timestamp, value in grouped.items()
    ]
