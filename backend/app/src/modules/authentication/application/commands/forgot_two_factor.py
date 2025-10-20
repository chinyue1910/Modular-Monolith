from dataclasses import dataclass
from datetime import datetime, timedelta


from src.modules.shared.application.providers import CacheProvider, EmailProvider
from src.modules.shared.domain.value_objects import UserId
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.repositories import UserRepository
from ..providers import OtpProvider


@dataclass
class ForgotTwoFactorCommand(Command):
    current_user_id: UserId



async def forgot_two_factor(
    command: ForgotTwoFactorCommand,
    user_repository: UserRepository,
    otp_provider: OtpProvider,
    cache_provider: CacheProvider,
    email_provider: EmailProvider,
):
    current_user = await user_repository.get_by_id(command.current_user_id)

    if cache_provider.ttl(f"otp_verification:{current_user.email}") > 5 * 60:
        raise ApplicationException("請勿頻繁操作，請稍後再試。", 400)

    otp_code = otp_provider.generate_totp(current_user.two_factor)
    cache_provider.set(f"otp_verification:{current_user.email}", otp_code, 5 * 60)

    await email_provider.send_email(
        to=current_user.email,
        subject="兩階段驗證",
        email_template=EmailProvider.EmailTemplate.OTP_VERIFICATION,
        otp_code=otp_code,
        end_time=(datetime.now() + timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S"),
    )
