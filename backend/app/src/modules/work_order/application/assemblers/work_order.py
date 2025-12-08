from ...domain.entities import WorkOrder
from ...domain.repositories import WorkOrderRepository, MaintainRuleRepository
from ..dtos import WorkOrderDto


class WorkOrderAssembler:
    def __init__(
        self,
        work_order_repository: WorkOrderRepository,
        maintain_rule_repository: MaintainRuleRepository,
    ):
        self._work_order_repository = work_order_repository
        self._maintain_rule_repository = maintain_rule_repository

    async def to_dto(self, work_order: WorkOrder) -> WorkOrderDto:
        maintain_rule = None

        if work_order.maintain_rule_id:
            maintain_rule = await self._maintain_rule_repository.get_by_id(
                work_order.maintain_rule_id
            )

        return WorkOrderDto(
            **work_order.to_dict(include={"id", "type", "status"}),
            title=work_order.info.title,
            device_name=work_order.device.name,
            plant_name=work_order.device.plant_name,
            assignee_name=work_order.assignee,
            dispatch_time=work_order.life_cycle.dispatch_time,
            approved_time=maintain_rule.life_cycle.approved_time if maintain_rule else None,
            expect_completed_time=work_order.life_cycle.expect_completed_time,
            created_at=work_order.timestamp.created_at,
            updated_at=work_order.timestamp.updated_at,
            completed_time=work_order.life_cycle.completed_time,
            cancelled_time=work_order.life_cycle.cancelled_time,
            creator=work_order.creator.name if work_order.creator else None,
            is_overdue=work_order.is_overdue,
            remark=work_order.info.remark,
        )
