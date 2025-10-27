from dataclasses import dataclass

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import CacheProvider, OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.repositories import UserRepository


@dataclass
class VerifyEmailCommand(Command):
    code: str


@authentication_module.handler(VerifyEmailCommand)
async def verify_email(
    command: VerifyEmailCommand,
    user_repository: UserRepository,
    cache_provider: CacheProvider,
    oauth2_provider: OAuth2Provider,
):
    current_user = await oauth2_provider.get_current_user()
    current_user = await user_repository.get_by_id(current_user.id)
    if current_user is None:
        raise ApplicationException("使用者不存在。", 404)

    verify_code = (
        cache_provider.get(f"email_verification:{current_user.profile.email}") == command.code
    )

    if not verify_code:
        raise ApplicationException("驗證碼不存在或已過期。", 400)
    if verify_code != command.code:
        raise ApplicationException("驗證碼錯誤。", 400)

    current_user.verify_email()
    await user_repository.persist(current_user)