from src.modules.identity.application import identity_module
from src.modules.iot_infra.domain.events import PlantDeletedEvent
from src.modules.notification.application.providers import NotifyProvider
from src.modules.shared.application.providers import CacheProvider
from src.modules.shared.domain.value_objects import PermissionMessage

from ...domain.repositories import UserRepository


@identity_module.add_domain_event_handler(PlantDeletedEvent)
async def plant_deleted(
    event: PlantDeletedEvent,
    user_repository: UserRepository,
    cache_provider: CacheProvider,
    notify_provider: NotifyProvider,
) -> None:
    users = await user_repository.get_by_plant_id(event.aggregate_id)
    for user in users:
        cache_provider.delete(f"user:{user.account}:permissions")
        await notify_provider.send_personal_message(
            account=user.account, message=PermissionMessage()
        )
