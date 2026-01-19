from datetime import datetime, timedelta
from logging import Logger

from src.modules.identity.domain.events import UserCreatedEvent
from src.modules.notification.application import notification_module
from src.modules.shared.application.providers import OtpProvider, CacheProvider

from ...domain.repositories import UserRepository
from ..providers import EmailProvider


@notification_module.register_handler(UserCreatedEvent)
async def user_created(
    event: UserCreatedEvent,
    otp_provider: OtpProvider,
    user_repository: UserRepository,
    email_provider: EmailProvider,
    cache_provider: CacheProvider,
    logger: Logger,
):
    logger.info(f"User {event.aggregate_id} created successfully.")
    user = await user_repository.get_by_id(event.aggregate_id)
    if user is None:
        return

    verify_code = otp_provider.generate_totp(user.two_factor.secret)

    cache_provider.set_value(f"email_verification:{user.email}", verify_code, 10 * 60)

    email_provider.send_email(
        to=user.email,
        subject="信箱驗證",
        message=f"你的信箱驗證碼為 {verify_code}，有效時間至 {(datetime.now() + timedelta(minutes=5)).strftime('%Y-%m-%d %H:%M:%S')}",
    )

    logger.info(f"User {user.email} created successfully.")
