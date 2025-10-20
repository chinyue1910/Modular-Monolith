from src.modules.authentication.domain.events import PermissionChangedEvent
from src.modules.shared.application import shared_module

from ...domain.value_objects import PermissionMessage
from ..providers import CacheProvider, NotifyProvider


@shared_module.handler(PermissionChangedEvent)
async def permission_changed(
    event: PermissionChangedEvent,
    cache_provider: CacheProvider,
    notify_provider: NotifyProvider,
):
    cache_provider.delete(f"user:{event.user_id}:permissions")
    await notify_provider.send_personal_message(user_id=event.user_id, message=PermissionMessage())
