from src.modules.work_order.application import work_order_module

from ...domain.events import PlantOverdueNotificationUpdatedEvent
from ...domain.repositories import PlantRepository, WorkOrderRepository
from ...domain.value_objects import WorkOrderStatus


@work_order_module.add_domain_event_handler(PlantOverdueNotificationUpdatedEvent)
async def plant_overdue_notification_updated(
    event: PlantOverdueNotificationUpdatedEvent,
    work_order_repository: WorkOrderRepository,
    plant_repository: PlantRepository,
) -> None:
    if (plant := await plant_repository.get_by_id(event.aggregate_id)) is None:
        return

    if plant.notification.overdue_notify is None:
        return

    work_orders = await work_order_repository.get_by_plant_id(
        plant_id=event.aggregate_id, status=[WorkOrderStatus.in_progress]
    )

    for work_order in work_orders:
        work_order.schedule_overdue(plant.notification.overdue_notify)
