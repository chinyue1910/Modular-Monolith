from dataclasses import dataclass, field
from datetime import datetime, timedelta

from src.modules.notification.application import notification_module
from src.modules.shared.application.providers import CacheProvider, OtpProvider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException, NotFoundException
from src.seedwork.domain.value_objects import CurrentUser

from ...domain.repositories import UserRepository
from ..providers import EmailProvider


@dataclass
class SendEmailVerifyCommand(Command):
    eta: datetime | None = field(default=datetime.now() + timedelta(minutes=5))


@notification_module.register_handler(SendEmailVerifyCommand)
async def send_email_verify(
    cache_provider: CacheProvider,
    otp_provider: OtpProvider,
    email_provider: EmailProvider,
    user_repository: UserRepository,
    current_user: CurrentUser,
):
    if (user := await user_repository.get_by_id(current_user.id)) is None:
        raise NotFoundException("使用者不存在。", 404)

    if cache_provider.ttl(f"email_verification:{user.email}") > 10 * 60:
        raise ApplicationException("請勿頻繁操作，請稍後再試。", 400)

    verify_code = otp_provider.generate_totp(user.two_factor.secret)
    cache_provider.set_value(f"email_verification:{user.email}", verify_code, 10 * 60)

    email_provider.send_email(
        to=user.email,
        subject="信箱驗證",
        message=f"你的信箱驗證碼為 {verify_code}，有效時間至 {(datetime.now() + timedelta(minutes=5)).strftime('%Y-%m-%d %H:%M:%S')}。",
    )
