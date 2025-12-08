from dataclasses import dataclass, field
from datetime import date

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import WorkOrderRepository
from ...domain.services import AccessPolicyService
from ..assemblers import WorkOrderAssembler
from ..dtos import MaintainRuleDto
from typing import Literal


@dataclass(kw_only=True)
class GetPlantUnderReviewMaintainRulesQuery(Query[list[MaintainRuleDto]]):
    plant_id: GenericUUID | None = field(default=None, metadata={"description": "廠區 ID"})
    device_ids: list[GenericUUID] = field(
        default_factory=list, metadata={"description": "設備 ID 列表"}
    )
    created_by_ids: list[GenericUUID] = field(
        default_factory=list, metadata={"description": "建立者 ID 列表"}
    )
    time_filter_type: Literal["reviewed_at", "created_at"] = field(
        default="reviewed_at", metadata={"description": "篩選類型"}
    )
    start_date: date | None = field(default=None, metadata={"description": "開始日期"})
    end_date: date | None = field(default=None, metadata={"description": "結束日期"})
    