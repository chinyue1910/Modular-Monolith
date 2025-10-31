from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import CacheProvider, NotifyProvider
from src.modules.shared.domain.value_objects import PermissionMessage

from src.modules.identity.domain.events import PermissionChangedEvent


@authentication_module.handler(PermissionChangedEvent)
async def permission_changed(
    event: PermissionChangedEvent, cache_provider: CacheProvider, notify_provider: NotifyProvider
):
    cache_provider.delete(f"user:{event.user_id}:permissions")
    await notify_provider.send_personal_message(user_id=event.user_id, message=PermissionMessage())
