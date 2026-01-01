from datetime import datetime

from src.modules.work_order.application import work_order_module

from ...domain.events import PlantNotificationUpdatedEvent
from ...domain.repositories import InstantCacheRepository
from ...domain.services import InstantCacheNotificationService


@work_order_module.add_domain_event_handler(PlantNotificationUpdatedEvent)
async def plant_notification_updated(
    event: PlantNotificationUpdatedEvent,
    instant_cache_repository: InstantCacheRepository,
    instant_cache_notification_service: InstantCacheNotificationService,
) -> None:
    instant_caches = await instant_cache_repository.get_by_plant_id(plant_id=event.aggregate_id)

    if event.trigger_by_id is None:
        return

    for instant_cache in instant_caches:
        if instant_cache.dispatched_at < datetime.now():
            continue

        await instant_cache_notification_service.update_instant_cache(
            instant_cache=instant_cache,
            device_id=instant_cache.device.id,
            dispatched_at=instant_cache.dispatched_at,
            info=instant_cache.info,
            remark=instant_cache.remark,
        )
