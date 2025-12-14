from ...domain.entities import WorkOrder
from ...domain.repositories import MaintainRuleRepository, PlantRepository
from ..dtos import WorkOrderDto


class WorkOrderAssembler:
    def __init__(
        self, maintain_rule_repository: MaintainRuleRepository, plant_repository: PlantRepository
    ):
        self._maintain_rule_repository: MaintainRuleRepository = maintain_rule_repository
        self._plant_repository: PlantRepository = plant_repository

    async def to_dto(self, work_order: WorkOrder) -> WorkOrderDto:
        maintain_rule = await self._maintain_rule_repository.get_by_work_order_id(work_order.id)

        plant = await self._plant_repository.get_by_device_id(work_order.device.id)

        return WorkOrderDto(
            **work_order.to_dict(include={"id", "type", "status", "pictures"}),
            info=work_order.info.info,
            device_name=work_order.device.name,
            plant_name=plant.name if plant else None,
            assignee_name=work_order.assignee,
            dispatch_time=work_order.process_life_cycle.dispatch_time,
            approved_time=maintain_rule.review_life_cycle.approved_time if maintain_rule else None,
            expect_completed_time=work_order.process_life_cycle.expect_completed_time,
            created_at=work_order.timestamp.created_at,
            updated_at=work_order.timestamp.updated_at,
            completed_time=work_order.process_life_cycle.completed_time,
            cancelled_time=work_order.process_life_cycle.cancelled_time,
            creator=work_order.creator.name if work_order.creator else None,
            is_overdue=work_order.is_overdue,
            remark=work_order.info.remark,
        )
