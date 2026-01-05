from datetime import datetime

from src.modules.work_order.application import work_order_module

from ...domain.entities import WorkOrder
from ...domain.events import PlantOverdueNotificationUpdatedEvent, WaitForNotificationEvent
from ...domain.repositories import PlantRepository, WorkOrderRepository


@work_order_module.add_domain_event_handler(PlantOverdueNotificationUpdatedEvent)
async def plant_overdue_notification_updated(
    event: PlantOverdueNotificationUpdatedEvent,
    work_order_repository: WorkOrderRepository,
    plant_repository: PlantRepository,
) -> None:
    if (plant := await plant_repository.get_by_id(event.aggregate_id)) is None:
        return

    work_orders = await work_order_repository.get_by_plant_id(plant_id=event.aggregate_id)

    if event.trigger_by_id is None:
        return

    for work_order in work_orders:
        work_order.reminder_version += 1

        if (
            plant.notification.overdue_notify
            and work_order.process_life_cycle.expect_completed_at
            and (
                eta := work_order.process_life_cycle.expect_completed_at
                - plant.notification.overdue_notify.delta
            )
            >= datetime.now()
        ):
            work_order.register_event(
                WaitForNotificationEvent(
                    aggregate_id=work_order.id,
                    aggregate_type=WorkOrder.__class__.__name__,
                    event_type=WaitForNotificationEvent.__name__,
                    eta=eta,
                    reminder_version=work_order.reminder_version,
                )
            )

        await work_order_repository.persist(work_order)
