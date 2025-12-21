from typing import Literal

from ...domain.entities import MaintainRule
from ...domain.repositories import MaintainRuleRepository, WorkOrderRepository
from ...domain.value_objects import MaintainRuleStatus, WorkOrderStatus
from ..dtos import MaintainRuleDto
from .work_order import WorkOrderAssembler


class MaintainRuleAssembler:
    def __init__(
        self,
        maintain_rule_repository: MaintainRuleRepository,
        work_order_repository: WorkOrderRepository,
        work_order_assembler: WorkOrderAssembler,
    ):
        self._maintain_rule_repository: MaintainRuleRepository = maintain_rule_repository
        self._work_order_repository: WorkOrderRepository = work_order_repository
        self._work_order_assembler: WorkOrderAssembler = work_order_assembler

    async def to_dto(self, maintain_rule: MaintainRule) -> MaintainRuleDto:
        work_orders = await self._work_order_repository.get_by_maintain_rule_id(maintain_rule.id)
        cancelled_work_orders = [
            work_order
            for work_order in work_orders
            if work_order.status == WorkOrderStatus.cancelled
        ]

        remain_status: Literal["ongoing", "terminated", None]
        match maintain_rule.status:
            case MaintainRuleStatus.approved:
                remain_status = "terminated" if maintain_rule.is_finished else "ongoing"
            case MaintainRuleStatus.cancelled:
                remain_status = "terminated"
            case _:
                remain_status = None

        if remain_status == "terminated" and len(cancelled_work_orders) != len(work_orders):
            remain_status = "ongoing"

        return MaintainRuleDto(
            **maintain_rule.to_dict(include={"id", "remark"}),
            title=maintain_rule.info.title,
            info=maintain_rule.info.info,
            device_name=maintain_rule.device.name,
            rejected_message=maintain_rule.review_life_cycle.rejected_message,
            created_at=maintain_rule.timestamp.created_at,
            reviewed_at=maintain_rule.review_life_cycle.reviewed_at,
            recurrence_type=maintain_rule.recurrence_rule.type
            if maintain_rule.recurrence_rule
            else None,
            cancelled_work_orders=[
                await self._work_order_assembler.to_dto(work_order)
                for work_order in cancelled_work_orders
            ],
            remain_status=remain_status,
            created_by_id=maintain_rule.creator.id if maintain_rule.creator else None,
            creator=maintain_rule.creator.name if maintain_rule.creator else None,
            is_overdue=maintain_rule.is_overdue,
            remark=maintain_rule.info.remark,
        )
