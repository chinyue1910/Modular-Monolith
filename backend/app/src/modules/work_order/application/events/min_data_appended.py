from datetime import datetime, timedelta

from src.modules.iot_infra.domain.events import MinDataAppendedEvent
from src.modules.work_order.application import work_order_module

from ...domain.events import (
    MaintenanceRuleVirtualWorkOrderScheduledEvent,
    MaintenanceRuleVirtualWorkOrderMaterializedEvent,
)
from ...domain.repositories import MaintenanceRuleRepository, PlantRepository, WorkOrderRepository
from ...domain.value_objects import RunningHoursRule
from ..services import RawDataService


@work_order_module.add_domain_event_handler(MinDataAppendedEvent)
async def min_data_appended(
    event: MinDataAppendedEvent,
    maintenance_rule_repository: MaintenanceRuleRepository,
    plant_repository: PlantRepository,
    raw_data_service: RawDataService,
    work_order_repository: WorkOrderRepository,
) -> None:
    maintenance_rules = await maintenance_rule_repository.get_active_run_hour_rules(
        event.aggregate_id
    )

    for maintenance_rule in maintenance_rules:
        if (plant := await plant_repository.get_by_device_id(maintenance_rule.device.id)) is None:
            continue

        work_orders = await work_order_repository.get_by_maintenance_rule_id(
            maintenance_rule_id=maintenance_rule.id
        )

        baseline_at = maintenance_rule.begin_at

        if len(work_orders) > 0:
            latest_work_order = max(
                work_orders,
                key=lambda work_order: work_order.process_life_cycle.dispatched_at,
            )

            if (
                latest_work_order.process_life_cycle.completed_at is None
                or latest_work_order.process_life_cycle.cancelled_at is None
            ):
                continue

            baseline_at = (
                latest_work_order.process_life_cycle.completed_at
                or latest_work_order.process_life_cycle.cancelled_at
            )

        if (
            not isinstance(maintenance_rule.recurrence_rule, RunningHoursRule)
            or await raw_data_service.get_running_hours(
                sensor_tag_id=event.aggregate_id,
                start_at=baseline_at,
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
