from dataclasses import dataclass
from datetime import datetime, timedelta

from src.modules.authentication.application import authentication_module
from src.modules.notification.application.providers import EmailProvider
from src.modules.shared.application.providers import CacheProvider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException, NotFoundException

from ...domain.repositories import UserRepository
from ..providers import OtpProvider


@dataclass
class ForgotTwoFactorCommand(Command): ...


@authentication_module.add_command_handler(ForgotTwoFactorCommand)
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

    if cache_provider.ttl(f"otp_verification:{current_user.profile.email}") > 5 * 60:
        raise ApplicationException("請勿頻繁操作，請稍後再試。", 400)

    otp_code = otp_provider.generate_totp(current_user.two_factor.secret)
    cache_provider.set_value(f"otp_verification:{current_user.profile.email}", otp_code, 5 * 60)

    email_provider.send_email(
        to=current_user.profile.email,
        subject="兩階段驗證",
        email_template="otp_verification",
        otp_code=otp_code,
        end_time=(datetime.now() + timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S"),
    )
