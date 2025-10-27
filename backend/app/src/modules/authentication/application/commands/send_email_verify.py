from dataclasses import dataclass
from datetime import datetime, timedelta

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import CacheProvider, EmailProvider, OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ..providers import OtpProvider
from ...domain.repositories import UserRepository


@dataclass
class SendEmailVerifyCommand(Command): ...


@authentication_module.handler(SendEmailVerifyCommand)
async def send_email_verify(
    oauth2_provider: OAuth2Provider,
    cache_provider: CacheProvider,
    otp_provider: OtpProvider,
    email_provider: EmailProvider,
    user_repository: UserRepository,
):
    current_user = await oauth2_provider.get_current_user()
    current_user = await user_repository.get_by_id(current_user.id)
    if current_user is None:
        raise ApplicationException("使用者不存在。", 404)

    if cache_provider.ttl(f"email_verification:{current_user.profile.email}") > 10 * 60:
        raise ApplicationException("請勿頻繁操作，請稍後再試。", 400)

    verify_code = otp_provider.generate_totp(current_user.two_factor.secret)
    cache_provider.set(f"email_verification:{current_user.profile.email}", verify_code, 10 * 60)

    email_provider.send_email(
        to=current_user.profile.email,
        subject="信箱驗證",
        email_template=EmailProvider.EmailTemplate.EMAIL_VERIFICATION,
        verify_code=verify_code,
        end_time=(datetime.now() + timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S"),
    )
