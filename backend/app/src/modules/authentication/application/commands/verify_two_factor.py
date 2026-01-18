from dataclasses import dataclass, field
from ipaddress import IPv4Address

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import CacheProvider, OtpProvider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException, NotFoundException
from src.seedwork.domain.value_objects import CurrentUser

from ...domain.repositories import UserRepository


@dataclass
class VerifyTwoFactorCommand(Command):
    code: str = field(metadata={"description": "The two-factor authentication code"})
    ip: IPv4Address = field(metadata={"description": "The user's IP address"})


@authentication_module.register_handler(VerifyTwoFactorCommand)
async def verify_two_factor(
    command: VerifyTwoFactorCommand,
    user_repository: UserRepository,
    otp_provider: OtpProvider,
    cache_provider: CacheProvider,
    current_user: CurrentUser,
):
    if (user := await user_repository.get_by_id(current_user.id)) is None:
        raise NotFoundException("當前使用者不存在。", 404)

    if otp_provider.verify_totp(user.two_factor.secret, command.code):
        user.verify_two_factor(command.ip)
        return await user_repository.persist(user)

    otp_code = cache_provider.get(f"otp_verification:{user.profile.email}")
    if otp_code and otp_code == command.code:
        user.verify_two_factor(command.ip)
        return await user_repository.persist(user)

    raise ApplicationException("兩階段驗證失敗。", 400)
