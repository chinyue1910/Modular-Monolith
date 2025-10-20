from dataclasses import dataclass
from datetime import datetime, timedelta


from src.modules.shared.application.providers import CacheProvider, EmailProvider
from src.modules.shared.domain.value_objects import UserId
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.repositories import UserRepository
from ..providers import OtpProvider


@dataclass
class SendEmailVerifyCommand(Command):
    current_user_id: UserId



async def send_email_verify(
    command: SendEmailVerifyCommand,
    user_repository: UserRepository,
    cache_provider: CacheProvider,
    otp_provider: OtpProvider,
    email_provider: EmailProvider,
):
    current_user = await user_repository.get_by_id(command.current_user_id)

    if cache_provider.ttl(f"email_verification:{current_user.email}") > 10 * 60:
        raise ApplicationException("請勿頻繁操作，請稍後再試。", 400)

    verify_code = otp_provider.generate_totp(current_user.two_factor)
    cache_provider.set(f"email_verification:{current_user.email}", verify_code, 10 * 60)

    await email_provider.send_email(
        to=current_user.email,
        subject="信箱驗證",
        email_template=EmailProvider.EmailTemplate.EMAIL_VERIFICATION,
        verify_code=verify_code,
        end_time=(datetime.now() + timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S"),
    )
