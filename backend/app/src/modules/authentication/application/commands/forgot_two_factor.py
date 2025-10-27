from dataclasses import dataclass
from datetime import datetime, timedelta

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import CacheProvider, EmailProvider, OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ..providers import OtpProvider
from ...domain.repositories import UserRepository


@dataclass
class ForgotTwoFactorCommand(Command): ...


@authentication_module.handler(ForgotTwoFactorCommand)
async def forgot_two_factor(
    otp_provider: OtpProvider,
    cache_provider: CacheProvider,
    email_provider: EmailProvider,
    oauth2_provider: OAuth2Provider,
    user_repository: UserRepository,
):
    current_user = await oauth2_provider.get_current_user()
    current_user = await user_repository.get_by_id(current_user.id)
    if current_user is None:
        raise ApplicationException("使用者不存在。", 404)

    if cache_provider.ttl(f"otp_verification:{current_user.profile.email}") > 5 * 60:
        raise ApplicationException("請勿頻繁操作，請稍後再試。", 400)

    otp_code = otp_provider.generate_totp(current_user.two_factor.secret)
    cache_provider.set(f"otp_verification:{current_user.profile.email}", otp_code, 5 * 60)

    email_provider.send_email(
        to=current_user.profile.email,
        subject="兩階段驗證",
        email_template=EmailProvider.EmailTemplate.OTP_VERIFICATION,
        otp_code=otp_code,
        end_time=(datetime.now() + timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S"),
    )
