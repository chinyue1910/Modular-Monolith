from datetime import datetime

from src.modules.work_order.application import work_order_module

from ...domain.entities import WorkOrder
from ...domain.events import WaitForNotificationEvent, WorkOrderStartedEvent
from ...domain.repositories import PlantRepository, WorkOrderRepository


@work_order_module.add_domain_event_handler(WorkOrderStartedEvent)
async def work_order_started(
    event: WorkOrderStartedEvent,
    work_order_repository: WorkOrderRepository,
    plant_repository: PlantRepository,
) -> None:
    if (work_order := await work_order_repository.get_by_id(event.aggregate_id)) is None:
        return

    if (plant := await plant_repository.get_by_device_id(work_order.device.id)) is None:
        return

    if not plant.notification.overdue_notify:
        return

    if work_order.process_life_cycle.expect_completed_at is None:
        return

    if (
        eta := work_order.process_life_cycle.expect_completed_at
        - plant.notification.overdue_notify.delta
    ) < datetime.now():
        return

    work_order.reminder_version += 1
    work_order.register_event(
        WaitForNotificationEvent(
            aggregate_id=work_order.id,
            aggregate_type=WorkOrder.__name__,
            event_type=WaitForNotificationEvent.__name__,
            eta=eta,
            reminder_version=work_order.reminder_version,
        )
    )
    await work_order_repository.persist(work_order)
