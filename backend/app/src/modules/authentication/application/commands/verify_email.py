from dataclasses import dataclass, field

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import CacheProvider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException, NotFoundException
from src.seedwork.domain.value_objects import CurrentUser

from ...domain.repositories import UserRepository


@dataclass
class VerifyEmailCommand(Command):
    code: str = field(metadata={"description": "The verification code sent to the user's email"})


@authentication_module.register_handler(VerifyEmailCommand)
async def verify_email(
    command: VerifyEmailCommand,
    user_repository: UserRepository,
    cache_provider: CacheProvider,
    current_user: CurrentUser,
):
    if (user := await user_repository.get_by_id(current_user.id)) is None:
        raise NotFoundException("當前使用者不存在。", 404)

    verify_code = cache_provider.get(f"email_verification:{user.profile.email}")

    if not verify_code:
        raise ApplicationException("驗證碼不存在或已過期。", 400)
    if verify_code != command.code:
        raise ApplicationException("驗證碼錯誤。", 400)

    user.verify_email()
    await user_repository.persist(user)
