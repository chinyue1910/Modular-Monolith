from src.modules.work_order.application import work_order_module

from ...domain.events import MaintenanceRuleExceptionCreatedEvent
from ...domain.repositories import InstantCacheRepository
from ...domain.services import InstantCacheNotificationService


@work_order_module.add_domain_event_handler(MaintenanceRuleExceptionCreatedEvent)
async def maintenance_rule_exception_created(
    event: MaintenanceRuleExceptionCreatedEvent,
    instant_cache_repository: InstantCacheRepository,
    instant_cache_notification_service: InstantCacheNotificationService,
) -> None:
    if (
        instant_cache := await instant_cache_repository.get_by_maintenance_rule_recurrence_at(
            maintenance_rule_id=event.aggregate_id,
            recurrence_at=event.recurrence_at,
        )
    ) is None:
        return

    if event.is_cancelled:
        return await instant_cache_repository.remove(instant_cache)

    await instant_cache_notification_service.update_instant_cache(
        instant_cache, event.device_id, event.dispatched_at, event.info, event.remark
    )
