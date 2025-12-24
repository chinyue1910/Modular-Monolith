from datetime import datetime, timedelta

from src.modules.authentication.application.providers import OtpProvider
from src.modules.identity.domain.events import UserCreatedEvent
from src.modules.notification.application import notification_module
from src.modules.notification.application.providers import EmailProvider

from ...domain.repositories import UserRepository


@notification_module.add_domain_event_handler(UserCreatedEvent)
async def user_created(
    event: UserCreatedEvent,
    otp_provider: OtpProvider,
    user_repository: UserRepository,
    email_provider: EmailProvider,
):
    user = await user_repository.get_by_id(event.aggregate_id)
    if user is None:
        return

    verify_code = otp_provider.generate_totp(user.two_factor.secret)

    email_provider.send_email(
        to=user.profile.email,
        subject="信箱驗證",
        email_template="email_verification",
        verify_code=verify_code,
        end_time=(datetime.now() + timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S"),
    )
