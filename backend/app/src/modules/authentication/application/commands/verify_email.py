from dataclasses import dataclass
from datetime import datetime

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import CacheProvider, UnitOfWorkProvider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.repositories import UserRepository
from ..providers import CurrentUserProvider


@dataclass
class VerifyEmailCommand(Command):
    code: str


@authentication_module.handler(VerifyEmailCommand)
async def verify_email(
    command: VerifyEmailCommand,
    user_repository: UserRepository,
    cache_provider: CacheProvider,
    current_user_provider: CurrentUserProvider,
    uow_provider: UnitOfWorkProvider,
):
    current_user = await current_user_provider.get_current_user()

    verify_code = cache_provider.get(f"email_verification:{current_user.email}") == command.code

    if not verify_code:
        raise ApplicationException("驗證碼不存在或已過期。", 400)
    if verify_code != command.code:
        raise ApplicationException("驗證碼錯誤。", 400)

    current_user.verified_at = datetime.now()
    await user_repository.persist(current_user)
    await uow_provider.commit()
