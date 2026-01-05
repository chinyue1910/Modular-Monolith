from datetime import datetime

from src.modules.work_order.application import work_order_module

from ...domain.entities import InstantCache
from ...domain.events import PlantDispatchNotificationUpdatedEvent, WaitForNotificationEvent
from ...domain.repositories import InstantCacheRepository, PlantRepository


@work_order_module.add_domain_event_handler(PlantDispatchNotificationUpdatedEvent)
async def plant_dispatch_notification_updated(
    event: PlantDispatchNotificationUpdatedEvent,
    instant_cache_repository: InstantCacheRepository,
    plant_repository: PlantRepository,
) -> None:
    if (plant := await plant_repository.get_by_id(event.aggregate_id)) is None:
        return

    instant_caches = await instant_cache_repository.get_by_plant_id(plant_id=event.aggregate_id)

    if event.trigger_by_id is None:
        return

    for instant_cache in instant_caches:
        instant_cache.reminder_version += 1

        if (
            plant.notification.dispatch_notify
            and (eta := instant_cache.dispatched_at - plant.notification.dispatch_notify.delta)
            >= datetime.now()
        ):
            instant_cache.register_event(
                WaitForNotificationEvent(
                    aggregate_id=instant_cache.id,
                    aggregate_type=InstantCache.__class__.__name__,
                    event_type=WaitForNotificationEvent.__name__,
                    eta=eta,
                    reminder_version=instant_cache.reminder_version,
                )
            )

        await instant_cache_repository.persist(instant_cache)
