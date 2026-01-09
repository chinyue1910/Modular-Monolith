from datetime import datetime, timedelta
from dataclasses import dataclass

from src.modules.work_order.application import work_order_module
from src.seedwork.application.commands import Command

from ...domain.events import (
    MaintenanceRuleVirtualWorkOrderScheduledEvent,
    MaintenanceRuleVirtualWorkOrderMaterializedEvent,
)
from ...domain.repositories import MaintenanceRuleRepository, PlantRepository, WorkOrderRepository
from ...domain.value_objects import RunningHoursRule, RecurrenceType
from ..services import RawDataService


@dataclass(kw_only=True)
class CheckRunningHoursRulesCommand(Command): ...


@work_order_module.add_command_handler(CheckRunningHoursRulesCommand)
async def check_running_hours_rules(
    maintenance_rule_repository: MaintenanceRuleRepository,
    plant_repository: PlantRepository,
    raw_data_service: RawDataService,
    work_order_repository: WorkOrderRepository,
) -> None:
    maintenance_rules = await maintenance_rule_repository.get_active_rules(
        RecurrenceType.running_hours
    )

    for maintenance_rule in maintenance_rules:
        baseline_at = maintenance_rule.begin_at

        work_orders = await work_order_repository.get_by_maintenance_rule_id(
            maintenance_rule_id=maintenance_rule.id
        )
        if (
            latest_work_order := max(
                work_orders,
                key=lambda work_order: work_order.process_life_cycle.dispatched_at,
                default=None,
            )
        ) is not None:
            if latest_work_order.process_life_cycle.completed_at is not None:
                baseline_at = latest_work_order.process_life_cycle.completed_at

            if latest_work_order.process_life_cycle.cancelled_at is not None:
                baseline_at = latest_work_order.process_life_cycle.cancelled_at

        if (
            not isinstance(maintenance_rule.recurrence_rule, RunningHoursRule)
            or await raw_data_service.get_running_hours(
                device_id=maintenance_rule.device.id, start_at=baseline_at
            )
            < maintenance_rule.recurrence_rule.hours
        ):
            continue

        recurrence_at = datetime.combine(
            datetime.now().date()
            if maintenance_rule.dispatched_at < datetime.now().time()
            else datetime.now().date() + timedelta(days=1),
            maintenance_rule.dispatched_at,
        )

        event_histories = await maintenance_rule_repository.get_event_history(maintenance_rule.id)

        if (plant := await plant_repository.get_by_device_id(maintenance_rule.device.id)) is None:
            continue

        if (
            not any(
                isinstance(event_history, MaintenanceRuleVirtualWorkOrderScheduledEvent)
                and event_history.recurrence_at == recurrence_at
                for event_history in event_histories
            )
            and plant.notification.dispatch_notify is not None
        ):
            maintenance_rule.schedule_virtual_work_order(
                recurrence_at=recurrence_at,
                dispatch_notify_config=plant.notification.dispatch_notify,
            )

        if not any(
            isinstance(event_history, MaintenanceRuleVirtualWorkOrderMaterializedEvent)
            and event_history.recurrence_at == recurrence_at
            for event_history in event_histories
        ):
            maintenance_rule.materialize_virtual_work_order(recurrence_at=recurrence_at)
