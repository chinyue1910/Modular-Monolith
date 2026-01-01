from dataclasses import dataclass, field
from datetime import datetime, timedelta

from src.modules.notification.application import notification_module
from src.modules.shared.application.providers import CacheProvider, OtpProvider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException, NotFoundException

from ...domain.repositories import UserRepository
from ..providers import EmailProvider


@dataclass
class ForgotTwoFactorCommand(Command):
    eta: datetime | None = field(default=datetime.now() + timedelta(minutes=5))


@notification_module.add_command_handler(ForgotTwoFactorCommand)
async def forgot_two_factor(
    command: ForgotTwoFactorCommand,
    otp_provider: OtpProvider,
    cache_provider: CacheProvider,
    email_provider: EmailProvider,
    user_repository: UserRepository,
):
    assert command.trigger_by_id is not None

    if (current_user := await user_repository.get_by_id(command.trigger_by_id)) is None:
        raise NotFoundException("使用者不存在。", 404)

    if cache_provider.ttl(f"otp_verification:{current_user.email}") > 5 * 60:
        raise ApplicationException("請勿頻繁操作，請稍後再試。", 400)

    otp_code = otp_provider.generate_totp(current_user.two_factor.secret)
    cache_provider.set_value(f"otp_verification:{current_user.email}", otp_code, 5 * 60)

    email_provider.send_email(
        to=current_user.email,
        subject="兩階段驗證",
        message=f"你的登入驗證碼為 {otp_code}，有效時間至 {(datetime.now() + timedelta(minutes=5)).strftime('%Y-%m-%d %H:%M:%S')}。",
    )
