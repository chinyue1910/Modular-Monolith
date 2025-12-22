from typing import Literal

from ...domain.entities import MaintenanceRule
from ...domain.repositories import MaintenanceRuleRepository, WorkOrderRepository
from ...domain.value_objects import MaintenanceRuleStatus, WorkOrderStatus
from ..dtos import MaintenanceRuleDto


class MaintenanceRuleAssembler:
    def __init__(
        self,
        maintenance_rule_repository: MaintenanceRuleRepository,
        work_order_repository: WorkOrderRepository,
    ):
        self._maintenance_rule_repository: MaintenanceRuleRepository = maintenance_rule_repository
        self._work_order_repository: WorkOrderRepository = work_order_repository

    async def to_dto(self, maintenance_rule: MaintenanceRule) -> MaintenanceRuleDto:
        work_orders = await self._work_order_repository.get_by_maintenance_rule_id(
            maintenance_rule.id
        )
        cancelled_work_orders = [
            work_order
            for work_order in work_orders
            if work_order.status == WorkOrderStatus.cancelled
        ]

        remain_status: Literal["ongoing", "terminated", None]
        match maintenance_rule.status:
            case MaintenanceRuleStatus.approved:
                remain_status = "terminated" if maintenance_rule.is_finished else "ongoing"
            case MaintenanceRuleStatus.cancelled:
                remain_status = "terminated"
            case _:
                remain_status = None

        if remain_status == "terminated" and len(cancelled_work_orders) != len(work_orders):
            remain_status = "ongoing"

        return MaintenanceRuleDto(
            **maintenance_rule.to_dict(include={"id", "remark"}),
            title=maintenance_rule.info.title,
            info=maintenance_rule.info.info,
            device_name=maintenance_rule.device.name,
            rejected_message=maintenance_rule.review_life_cycle.rejected_message,
            created_at=maintenance_rule.timestamp.created_at,
            reviewed_at=maintenance_rule.review_life_cycle.reviewed_at,
            cancelled_work_orders=len(cancelled_work_orders),
            remain_status=remain_status,
            created_by_id=maintenance_rule.creator.id if maintenance_rule.creator else None,
            creator=maintenance_rule.creator.name if maintenance_rule.creator else None,
            is_overdue=maintenance_rule.is_overdue,
            remark=maintenance_rule.info.remark,
        )
