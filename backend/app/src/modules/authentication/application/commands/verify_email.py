from dataclasses import dataclass
from datetime import datetime


from src.modules.shared.application.providers import CacheProvider
from src.modules.shared.domain.value_objects import UserId
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.repositories import UserRepository


@dataclass
class VerifyEmailCommand(Command):
    code: str
    current_user_id: UserId



async def verify_email(
    command: VerifyEmailCommand,
    user_repository: UserRepository,
    cache_provider: CacheProvider,
):
    current_user = await user_repository.get_by_id(command.current_user_id)

    verify_code = cache_provider.get(f"email_verification:{current_user.email}") == command.code

    if not verify_code:
        raise ApplicationException("驗證碼不存在或已過期。", 400)
    if verify_code != command.code:
        raise ApplicationException("驗證碼錯誤。", 400)

    current_user.verified_at = datetime.now()
    await user_repository.persist(current_user)
