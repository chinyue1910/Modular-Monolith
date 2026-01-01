from ...domain.entities import InstantCache
from ...domain.repositories import MaintenanceRuleRepository, PlantRepository
from ..dtos import WorkOrderDto
from ...domain.value_objects import WorkOrderStatus
from datetime import datetime


class InstantCacheAssembler:
    def __init__(
        self,
        maintenance_rule_repository: MaintenanceRuleRepository,
        plant_repository: PlantRepository,
    ):
        self._maintenance_rule_repository: MaintenanceRuleRepository = maintenance_rule_repository
        self._plant_repository: PlantRepository = plant_repository

    async def to_dto(self, instant_cache: InstantCache) -> WorkOrderDto:
        if (
            maintenance_rule := await self._maintenance_rule_repository.get_by_id(
                instant_cache.maintenance_rule_id
            )
        ) is None:
            raise ValueError("Maintenance rule not found")

        plant = await self._plant_repository.get_by_device_id(instant_cache.device.id)

        return WorkOrderDto(
            **instant_cache.to_dict(
                include={"id", "info", "maintenance_rule_id", "dispatched_at", "remark"}
            ),
            type=maintenance_rule.work_order_type,
            status=WorkOrderStatus.scheduled
            if instant_cache.dispatched_at > datetime.now()
            else WorkOrderStatus.pending,
            device_name=instant_cache.device.name,
            plant_name=plant.name if plant else None,
            created_at=instant_cache.timestamp.created_at,
            updated_at=instant_cache.timestamp.updated_at,
            approved_at=maintenance_rule.review_life_cycle.approved_at,
            creator=maintenance_rule.created_event.trigger_name
            if maintenance_rule.created_event
            else None,
            is_overdue=datetime.now() > instant_cache.dispatched_at,
        )
