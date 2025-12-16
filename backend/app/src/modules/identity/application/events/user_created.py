from datetime import datetime, timedelta

from src.modules.authentication.application.providers import OtpProvider
from src.modules.identity.application import identity_module
from src.modules.shared.application.providers import EmailProvider
from ...domain.repositories import UserRepository

from ...domain.events import UserCreatedEvent


@identity_module.add_domain_event_handler(UserCreatedEvent)
async def user_created(
    event: UserCreatedEvent,
    otp_provider: OtpProvider,
    email_provider: EmailProvider,
    user_repository: UserRepository,
):
    user = await user_repository.get_by_id(event.aggregate_id)
    if user is None:
        return

    verify_code = otp_provider.generate_totp(user.two_factor.secret)

    email_provider.send_email(
        to=user.profile.email,
        subject="信箱驗證",
        email_template=EmailProvider.EmailTemplate.EMAIL_VERIFICATION,
        verify_code=verify_code,
        end_time=(datetime.now() + timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S"),
    )
