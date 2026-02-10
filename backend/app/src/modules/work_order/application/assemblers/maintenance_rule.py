from typing import Literal

from ...domain.entities import MaintenanceRule
from ...domain.repositories import MaintenanceRuleRepository, PlantRepository, WorkOrderRepository
from ...domain.value_objects import (
    MaintenanceRuleStatus,
    WorkOrderStatus,
    IntervalDaysRule,
    RunningHoursRule,
    TimesEndRule,
    UntilEndRule,
)
from ..dtos import MaintenanceRuleDto
from .work_order import WorkOrderAssembler


class MaintenanceRuleAssembler:
    def __init__(
        self,
        maintenance_rule_repository: MaintenanceRuleRepository,
        work_order_repository: WorkOrderRepository,
        plant_repository: PlantRepository,
        work_order_assembler: WorkOrderAssembler,
    ):
        self._maintenance_rule_repository: MaintenanceRuleRepository = maintenance_rule_repository
        self._work_order_repository: WorkOrderRepository = work_order_repository
        self._plant_repository: PlantRepository = plant_repository
        self._work_order_assembler: WorkOrderAssembler = work_order_assembler

    async def to_dto(self, maintenance_rule: MaintenanceRule) -> MaintenanceRuleDto:
        work_orders = await self._work_order_repository.get_by_maintenance_rule_id(
            maintenance_rule.id
        )
        cancelled_work_orders = [
            work_order
            for work_order in work_orders
            if work_order.status == WorkOrderStatus.cancelled
        ]

        remain_status: Literal["ongoing", "terminated"] | None
        match maintenance_rule.status:
            case MaintenanceRuleStatus.approved:
                remain_status = (
                    "terminated"
                    if maintenance_rule.check_finished(occurrences=len(work_orders))
                    else "ongoing"
                )
            case MaintenanceRuleStatus.cancelled:
                remain_status = "terminated"
            case _:
                remain_status = None

        if remain_status == "terminated" and len(cancelled_work_orders) != len(work_orders):
            remain_status = "ongoing"

        plant = await self._plant_repository.get_by_device_id(maintenance_rule.device.id)

        return MaintenanceRuleDto(
            id=maintenance_rule.id,
            start_at=maintenance_rule.start_at,
            dispatched_at=maintenance_rule.dispatched_at,
            title=maintenance_rule.info.title,
            info=maintenance_rule.info.info,
            device_id=maintenance_rule.device.id,
            device_name=maintenance_rule.device.name,
            plant_name=plant.name if plant else None,
            remark=maintenance_rule.info.remark,
            recurrence_type=maintenance_rule.recurrence_rule.type
            if maintenance_rule.recurrence_rule
            else None,
            recurrence_period=maintenance_rule.recurrence_rule.period
            if isinstance(maintenance_rule.recurrence_rule, IntervalDaysRule)
            else maintenance_rule.recurrence_rule.hours
            if isinstance(maintenance_rule.recurrence_rule, RunningHoursRule)
            else None,
            recurrence_unit=maintenance_rule.recurrence_rule.unit
            if isinstance(maintenance_rule.recurrence_rule, IntervalDaysRule)
            else None,
            end_rule_type=maintenance_rule.end_rule.type if maintenance_rule.end_rule else None,
            end_rule_value=maintenance_rule.end_rule.times
            if isinstance(maintenance_rule.end_rule, TimesEndRule)
            else maintenance_rule.end_rule.end_at
            if isinstance(maintenance_rule.end_rule, UntilEndRule)
            else None,
            created_at=maintenance_rule.timestamp.created_at,
            rejected_message=maintenance_rule.review_life_cycle.rejected_message,
            reviewed_at=maintenance_rule.review_life_cycle.reviewed_at,
            cancelled_at=maintenance_rule.review_life_cycle.cancelled_at,
            remain_status=remain_status,
            work_orders=[
                await self._work_order_assembler.to_dto(work_order) for work_order in work_orders
            ],
            created_by_id=maintenance_rule.created_event.trigger_by_id
            if maintenance_rule.created_event
            else None,
            creator=maintenance_rule.created_event.trigger_name
            if maintenance_rule.created_event
            else None,
            is_overdue=maintenance_rule.is_overdue,
        )
