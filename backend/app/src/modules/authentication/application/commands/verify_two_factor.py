from dataclasses import dataclass, field
from ipaddress import IPv4Address

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import CacheProvider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.repositories import UserRepository
from ..providers import OtpProvider, OAuth2Provider


@dataclass
class VerifyTwoFactorCommand(Command):
    code: str = field(metadata={"description": "The two-factor authentication code"})
    ip: IPv4Address = field(metadata={"description": "The user's IP address"})


@authentication_module.add_command_handler(VerifyTwoFactorCommand)
async def verify_two_factor(
    command: VerifyTwoFactorCommand,
    user_repository: UserRepository,
    otp_provider: OtpProvider,
    cache_provider: CacheProvider,
    oauth2_provider: OAuth2Provider,
):
    current_user = await oauth2_provider.get_current_user()

    if otp_provider.verify_totp(current_user.two_factor.secret, command.code):
        current_user.verify_two_factor(command.ip)
        return await user_repository.persist(current_user)

    otp_code = cache_provider.get(f"otp_verification:{current_user.profile.email}")
    if otp_code and otp_code == command.code:
        current_user.verify_two_factor(command.ip)
        return await user_repository.persist(current_user)

    raise ApplicationException("兩階段驗證失敗。", 400)
