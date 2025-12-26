from src.modules.identity.application import identity_module
from src.modules.iot_infra.domain.events import PlantDeletedEvent
from src.modules.shared.application.providers import CacheProvider

from ...domain.events import UserPermissionChangedEvent
from ...domain.repositories import UserRepository


@identity_module.add_domain_event_handler(PlantDeletedEvent)
async def plant_deleted(
    event: PlantDeletedEvent,
    user_repository: UserRepository,
    cache_provider: CacheProvider,
) -> None:
    users = await user_repository.get_by_plant_id(event.aggregate_id)
    for user in users:
        cache_provider.delete(f"user:{user.account}:permissions")
        user.register_event(
            UserPermissionChangedEvent(
                correlation_id=event.correlation_id,
                aggregate_id=user.id,
                aggregate_type=user.__class__.__name__,
                event_type=UserPermissionChangedEvent.__name__,
                message=f"案場 {event.aggregate_id} 已刪除",
            )
        )
