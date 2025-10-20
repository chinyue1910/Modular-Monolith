from datetime import datetime, timedelta

from src.modules.shared.application.providers import EmailProvider
from src.modules.authentication.application import authentication_module


from ...application.providers import OtpProvider
from ...domain.events import UserCreatedEvent


@authentication_module.handler(UserCreatedEvent)
async def user_created(
    event: UserCreatedEvent, otp_provider: OtpProvider, email_provider: EmailProvider
):
    verify_code = otp_provider.generate_totp(event.two_factor)

    email_provider.send_email(
        to=event.email,
        subject="信箱驗證",
        email_template=EmailProvider.EmailTemplate.EMAIL_VERIFICATION,
        verify_code=verify_code,
        end_time=(datetime.now() + timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S"),
    )
