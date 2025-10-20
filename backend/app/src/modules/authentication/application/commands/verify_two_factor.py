from dataclasses import dataclass


from src.modules.shared.application.providers import CacheProvider
from src.modules.shared.domain.value_objects import UserId
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.repositories import UserRepository
from ..providers import OtpProvider


@dataclass
class VerifyTwoFactorCommand(Command):
    code: str
    ip: str
    current_user_id: UserId



async def verify_two_factor(
    command: VerifyTwoFactorCommand,
    user_repository: UserRepository,
    otp_provider: OtpProvider,
    cache_provider: CacheProvider,
):
    current_user = await user_repository.get_by_id(command.current_user_id)

    if otp_provider.verify_totp(current_user.two_factor, command.code):
        current_user.ip = command.ip
        await user_repository.persist(current_user)

    otp_code = cache_provider.get(f"otp_verification:{current_user.email}")
    if otp_code and otp_code == command.code:
        current_user.ip = command.ip
        await user_repository.persist(current_user)

    raise ApplicationException("兩階段驗證失敗。", 400)
