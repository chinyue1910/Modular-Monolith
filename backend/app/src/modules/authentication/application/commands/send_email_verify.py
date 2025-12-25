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
class SendEmailVerifyCommand(Command): ...


@authentication_module.add_command_handler(SendEmailVerifyCommand)
async def send_email_verify(
    command: SendEmailVerifyCommand,
    cache_provider: CacheProvider,
    otp_provider: OtpProvider,
    email_provider: EmailProvider,
    user_repository: UserRepository,
):
    assert command.trigger_by_id is not None

    if (current_user := await user_repository.get_by_id(command.trigger_by_id)) is None:
        raise NotFoundException("使用者不存在。", 404)

    if cache_provider.ttl(f"email_verification:{current_user.profile.email}") > 10 * 60:
        raise ApplicationException("請勿頻繁操作，請稍後再試。", 400)

    verify_code = otp_provider.generate_totp(current_user.two_factor.secret)
    cache_provider.set_value(
        f"email_verification:{current_user.profile.email}", verify_code, 10 * 60
    )

    email_provider.send_email(
        to=current_user.profile.email,
        subject="信箱驗證",
        email_template="email_verification",
        verify_code=verify_code,
        end_time=(datetime.now() + timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S"),
    )
