from dataclasses import dataclass, field
from ipaddress import IPv4Address

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import CacheProvider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException, NotFoundException

from ...domain.repositories import UserRepository
from ..providers import OtpProvider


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
):
    assert command.trigger_by_id is not None

    if (current_user := await user_repository.get_by_id(command.trigger_by_id)) is None:
        raise NotFoundException("當前使用者不存在。", 404)

    if otp_provider.verify_totp(current_user.two_factor.secret, command.code):
        current_user.verify_two_factor(command.ip)
        return await user_repository.persist(current_user)

    otp_code = cache_provider.get(f"otp_verification:{current_user.profile.email}")
    if otp_code and otp_code == command.code:
        current_user.verify_two_factor(command.ip)
        return await user_repository.persist(current_user)

    raise ApplicationException("兩階段驗證失敗。", 400)
