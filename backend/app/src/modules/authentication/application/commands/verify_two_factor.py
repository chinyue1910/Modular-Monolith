from dataclasses import dataclass
from ipaddress import IPv4Interface

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import (
    CacheProvider,
    UnitOfWorkProvider,
    OAuth2Provider,
)
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.repositories import UserRepository
from ..providers import OtpProvider


@dataclass
class VerifyTwoFactorCommand(Command):
    code: str
    ip: str


@authentication_module.handler(VerifyTwoFactorCommand)
async def verify_two_factor(
    command: VerifyTwoFactorCommand,
    user_repository: UserRepository,
    otp_provider: OtpProvider,
    cache_provider: CacheProvider,
    oauth2_provider: OAuth2Provider,
    uow_provider: UnitOfWorkProvider,
):
    current_user = await oauth2_provider.get_current_user()
    current_user = await user_repository.get_by_id(current_user.id)
    if current_user is None:
        raise ApplicationException("使用者不存在。", 404)

    if otp_provider.verify_totp(current_user.two_factor, command.code):
        current_user.ip = IPv4Interface(command.ip)
        await user_repository.persist(current_user)
        return uow_provider.commit()

    otp_code = cache_provider.get(f"otp_verification:{current_user.email}")
    if otp_code and otp_code == command.code:
        current_user.ip = IPv4Interface(command.ip)
        await user_repository.persist(current_user)
        return uow_provider.commit()

    raise ApplicationException("兩階段驗證失敗。", 400)
