from ...domain.entities import WorkOrder
from ...domain.repositories import MaintenanceRuleRepository, PlantRepository
from ..dtos import WorkOrderDto


class WorkOrderAssembler:
    def __init__(
        self,
        maintenance_rule_repository: MaintenanceRuleRepository,
        plant_repository: PlantRepository,
    ):
        self._maintenance_rule_repository: MaintenanceRuleRepository = maintenance_rule_repository
        self._plant_repository: PlantRepository = plant_repository

    async def to_dto(self, work_order: WorkOrder) -> WorkOrderDto:
        maintenance_rule = await self._maintenance_rule_repository.get_by_id(
            work_order.maintenance_rule_id
        )

        plant = await self._plant_repository.get_by_device_id(work_order.device.id)

        return WorkOrderDto(
            id=work_order.id,
            type=work_order.type,
            status=work_order.status,
            maintenance_rule_id=work_order.maintenance_rule_id,
            picture_ids=work_order.picture_ids or [],
            info=work_order.info.info,
            device_name=work_order.device.name,
            plant_name=plant.name if plant else None,
            assignee_name=work_order.assignee,
            dispatched_at=work_order.process_life_cycle.dispatched_at,
            approved_at=maintenance_rule.review_life_cycle.approved_at
            if maintenance_rule
            else None,
            expect_completed_at=work_order.process_life_cycle.expect_completed_at,
            created_at=work_order.timestamp.created_at,
            updated_at=work_order.timestamp.updated_at,
            completed_at=work_order.process_life_cycle.completed_at,
            cancelled_at=work_order.process_life_cycle.cancelled_at,
            cancelled_message=work_order.process_life_cycle.cancelled_message,
            creator=work_order.created_event.trigger_name if work_order.created_event else None,
            is_overdue=work_order.is_overdue,
            remark=work_order.info.remark,
        )
