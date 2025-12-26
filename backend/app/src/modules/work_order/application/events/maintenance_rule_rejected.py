from typing import Literal

from src.modules.work_order.application import work_order_module

from ...domain.events import MaintenanceRuleRejectedEvent
from ...domain.repositories import MaintenanceRuleRepository, PlantRepository


@work_order_module.add_domain_event_handler(MaintenanceRuleRejectedEvent)
async def maintenance_rule_rejected(
    event: MaintenanceRuleRejectedEvent,
    maintenance_rule_repository: MaintenanceRuleRepository,
    plant_repository: PlantRepository,
) -> None:
    if (
        maintenance_rule := await maintenance_rule_repository.get_by_id(event.aggregate_id)
    ) is None:
        return

    if (plant := await plant_repository.get_by_device_id(maintenance_rule.device.id)) is None:
        return

    if not plant.notification.reject_notify:
        return

    channels: list[Literal["email", "line", "notify"]] = ["notify"]
    if plant.notification.channels:
        channels.extend(plant.notification.channels)

    notifyees = {
        audit_log.trigger_by_id
        for audit_log in maintenance_rule.audit_logs
        if audit_log.trigger_by_id is not None
    }
    for notifyee in notifyees:
        for channel in channels:
            plant.notify(
                correlation_id=event.correlation_id,
                aggregate_root=maintenance_rule,
                notifyee_id=notifyee,
                notify_channel=channel,
                notify_message=f"維運規則 {maintenance_rule.info.title} 已被 {maintenance_rule.rejected_event.trigger_name if maintenance_rule.rejected_event else '系統'} 駁回",
            )
