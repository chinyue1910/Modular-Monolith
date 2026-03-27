from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal, cast, Any

import pandas as pd
from src.modules.ems.application import ems_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.services import AccessPolicyService
from ..dtos import ContractedDemandsDto


_GROUP_TYPE_FREQ = {"quarters": "15min", "hours": "1h", "days": "1d"}


@dataclass
class GetPlantContractedDemandsQuery(Query[list[ContractedDemandsDto]]):
    plant_id: GenericUUID = field(metadata={"description": "案場ID"})
    start_at: datetime = field(metadata={"description": "起始時間"})
    end_at: datetime = field(metadata={"description": "結束時間"})
    group_type: Literal["quarters", "hours", "days"] = field(
        default="quarters", metadata={"description": "分組方式"}
    )
    aligned_start: datetime = field(init=False, metadata={"description": "對齊15分鐘的起始時間"})
    aligned_end: datetime = field(init=False, metadata={"description": "對齊15分鐘的結束時間"})

    def __post_init__(self):
        self.aligned_start = pd.Timestamp(self.start_at).ceil("15min").to_pydatetime()
        self.aligned_end = (
            (pd.Timestamp(self.end_at) - pd.Timedelta(minutes=15)).floor("15min").to_pydatetime()
        )


@ems_module.register_handler(GetPlantContractedDemandsQuery)
async def get_plant_contracted_demands(
    query: GetPlantContractedDemandsQuery,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
) -> list[ContractedDemandsDto]:
    plant = await access_policy_service.can_access_plant(query.plant_id, current_user.id)

    full_range = pd.date_range(
        query.aligned_start,
        query.aligned_end,
        freq=_GROUP_TYPE_FREQ[query.group_type],
        inclusive="both",
        tz="Asia/Taipei",
    )

    if not len(plant.contracted_demands):
        return [
            ContractedDemandsDto(timestamp=ts.to_pydatetime(), demand_kw=None) for ts in full_range
        ]

    demand_kw_map = pd.Series(
        data=[float(contracted_demand.demand_kw) for contracted_demand in plant.contracted_demands],
        index=pd.to_datetime(
            [contracted_demand.effective_date for contracted_demand in plant.contracted_demands]
        ).tz_localize("Asia/Taipei"),
    ).sort_index()

    contracted_demand_series = demand_kw_map.reindex(full_range.normalize(), method="ffill")
    contracted_demand_series.index = full_range

    return [
        ContractedDemandsDto(
            timestamp=ts.to_pydatetime(),
            demand_kw=float(cast(Any, val)) if pd.notna(val) else None,
        )
        for ts, val in contracted_demand_series.sort_index().items()
        if isinstance(ts, pd.Timestamp)
    ]
