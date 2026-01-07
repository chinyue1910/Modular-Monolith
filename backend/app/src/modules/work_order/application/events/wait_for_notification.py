from dataclasses import asdict
import hashlib
import json

from src.modules.work_order.application import work_order_module

from ...domain.entities import MaintenanceRule
from ...domain.events import WaitForNotificationEvent
from ...domain.repositories import (
    MaintenanceRuleRepository,
    PlantRepository,
    WorkOrderRepository,
)
from ...domain.value_objects import WorkOrderStatus


@work_order_module.add_domain_event_handler(WaitForNotificationEvent)
async def wait_for_notification(
    event: WaitForNotificationEvent,
    maintenance_rule_repository: MaintenanceRuleRepository,
    work_order_repository: WorkOrderRepository,
    plant_repository: PlantRepository,
) -> None:
    maintenance_rule: MaintenanceRule | None = None

    match event.aggregate_type:
        case "MaintenanceRule":
            if (
                maintenance_rule := await maintenance_rule_repository.get_by_id(event.aggregate_id)
            ) is None:
                return

        case "WorkOrder":
            if (work_order := await work_order_repository.get_by_id(event.aggregate_id)) is None:
                return

            if work_order.status != WorkOrderStatus.in_progress:
                return

            if (
                maintenance_rule := await maintenance_rule_repository.get_by_id(
                    work_order.maintenance_rule_id
                )
            ) is None:
                return
        case _:
            return

    if (plant := await plant_repository.get_by_device_id(maintenance_rule.device.id)) is None:
        return

    match event.aggregate_type:
        case "MaintenanceRule":
            if not plant.notification.dispatch_notify:
                return

            if (
                exception := maintenance_rule.get_virtual_work_order_exception(event.recurrence_at)
            ) is not None and exception.is_cancelled:
                return

            dispatched_at = event.recurrence_at if exception is None else exception.dispatched_at

            if (
                hashlib.sha256(
                    json.dumps(
                        {
                            "dispatched_at": dispatched_at,
                            "notification": asdict(plant.notification.dispatch_notify)
                            if plant.notification.dispatch_notify
                            else None,
                        }
                    ).encode()
                ).hexdigest()
                != event.version_hash
            ):
                return

        case "WorkOrder":
            if not plant.notification.overdue_notify:
                return

    notifyees = {
        audit_log.trigger_by_id
        for audit_log in maintenance_rule.audit_logs
        if audit_log.trigger_by_id is not None
    }

    plant.notify(
        notifyee_ids=list(notifyees),
        notify_message=f"維運規則 {maintenance_rule.info.title} 工單 {maintenance_rule.info.info} {'即將派工' if event.aggregate_type == 'MaintenanceRule' else '即將逾期'}",
    )
