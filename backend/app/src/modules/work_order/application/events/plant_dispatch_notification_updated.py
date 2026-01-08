from src.modules.work_order.application import work_order_module
from src.seedwork.application.event_bus import EventBus

from ...domain.events import PlantDispatchNotificationUpdatedEvent
from ...domain.repositories import MaintenanceRuleRepository, PlantRepository
from ...domain.value_objects import MaintenanceRuleStatus
from ..commands import ScheduleVirtualWorkOrderCommand


@work_order_module.add_domain_event_handler(PlantDispatchNotificationUpdatedEvent)
async def plant_dispatch_notification_updated(
    event: PlantDispatchNotificationUpdatedEvent,
    plant_repository: PlantRepository,
    maintenance_rule_repository: MaintenanceRuleRepository,
    event_bus: EventBus,
) -> None:
    if (plant := await plant_repository.get_by_id(event.aggregate_id)) is None:
        return

    if plant.notification.dispatch_notify is None:
        return

    maintenance_rules = await maintenance_rule_repository.get_by_plant_id(
        plant_id=event.aggregate_id,
        status=MaintenanceRuleStatus.approved,
    )

    for maintenance_rule in maintenance_rules:
        await event_bus.execute_command(
            ScheduleVirtualWorkOrderCommand(maintenance_rule_id=maintenance_rule.id)
        )
