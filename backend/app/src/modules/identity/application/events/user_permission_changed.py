from src.modules.identity.domain.events import UserPermissionChangedEvent
from src.modules.notification.application import notification_module
from src.modules.notification.application.events import NotificationTriggeredEvent
from src.modules.notification.domain.value_object import NotifyType

from ...domain.repositories import UserRepository


@notification_module.add_domain_event_handler(UserPermissionChangedEvent)
async def user_permission_changed(
    event: UserPermissionChangedEvent, user_repository: UserRepository
):
    user = await user_repository.get_by_id(event.aggregate_id)
    if user is None:
        return

    user.register_event(
        NotificationTriggeredEvent(
            correlation_id=event.correlation_id,
            aggregate_id=event.aggregate_id,
            aggregate_type=event.aggregate_type,
            event_type=event.event_type,
            notify_type=NotifyType.PERMISSION,
            notifyee_id=event.aggregate_id,
            notify_channel="notify",
            notify_message=f"角色 {event.aggregate_id} 已更新",
        )
    )
