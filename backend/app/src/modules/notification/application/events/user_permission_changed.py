from src.modules.identity.domain.events import UserPermissionChangedEvent
from src.modules.notification.application import notification_module
from ..providers import NotifyProvider
from ...domain.value_object import PermissionMessage

from ...domain.repositories import UserRepository


@notification_module.register_handler(UserPermissionChangedEvent)
async def user_permission_changed(
    event: UserPermissionChangedEvent,
    user_repository: UserRepository,
    notify_provider: NotifyProvider,
):
    user = await user_repository.get_by_id(event.aggregate_id)
    if user is None:
        return

    # TODO: 實做避免重複發放通知

    await notify_provider.send_broadcast_message(
        account=user.account,
        message=PermissionMessage(
            message=f"角色 {event.aggregate_id} 已更新",
        ),
    )
