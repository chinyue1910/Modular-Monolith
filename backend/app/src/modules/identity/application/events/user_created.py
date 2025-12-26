from datetime import datetime, timedelta

from src.modules.identity.application import identity_module
from src.modules.notification.application.events import NotificationTriggeredEvent
from src.modules.shared.application.providers import OtpProvider

from ...domain.events import UserCreatedEvent
from ...domain.repositories import UserRepository


@identity_module.add_domain_event_handler(UserCreatedEvent)
async def user_created(
    event: UserCreatedEvent,
    otp_provider: OtpProvider,
    user_repository: UserRepository,
):
    user = await user_repository.get_by_id(event.aggregate_id)
    if user is None:
        return

    verify_code = otp_provider.generate_totp(user.two_factor.secret)

    user.register_event(
        NotificationTriggeredEvent(
            correlation_id=event.correlation_id,
            aggregate_id=user.id,
            aggregate_type=user.__class__.__name__,
            event_type=event.__class__.__name__,
            notifyee_id=user.id,
            notify_channel="email",
            notify_subject="信箱驗證",
            notify_message=f"你的信箱驗證碼為 {verify_code}，有效時間至 {(datetime.now() + timedelta(minutes=5)).strftime('%Y-%m-%d %H:%M:%S')}",
        )
    )
