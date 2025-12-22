from src.modules.work_order.application import work_order_module

from ...domain.events import MaintenanceRuleExceptionCreatedEvent
from ...domain.repositories import MaintenanceRuleRepository
from ..services import InstantCacheService


@work_order_module.add_domain_event_handler(MaintenanceRuleExceptionCreatedEvent)
async def maintenance_rule_exception_created(
    event: MaintenanceRuleExceptionCreatedEvent,
    instant_cache_service: InstantCacheService,
    maintenance_rule_repository: MaintenanceRuleRepository,
) -> None:
    maintenance_rule = await maintenance_rule_repository.get_by_id(event.aggregate_id)
    if maintenance_rule is None:
        return

    await instant_cache_service.update(
        maintenance_rule_id=maintenance_rule.id,
        recurrence_at=event.recurrence_at,
        dispatched_at=event.dispatched_at,
        device_id=event.device_id,
        info=event.info,
        remark=event.remark,
    )
