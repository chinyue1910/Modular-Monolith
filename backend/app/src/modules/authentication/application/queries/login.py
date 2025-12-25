from dataclasses import dataclass, field

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import PasswordProvider
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query

from ...domain.repositories import UserRepository
from ..dtos import LoginOutput
from ..providers import TokenProvider


@dataclass
class LoginQuery(Query[LoginOutput]):
    account: str = field(metadata={"description": "The user's account"})
    password: str = field(metadata={"description": "The user's password"})


@authentication_module.add_query_handler(LoginQuery)
async def login(
    query: LoginQuery,
    user_repository: UserRepository,
    password_provider: PasswordProvider,
    token_provider: TokenProvider,
) -> LoginOutput:
    if (
        user := await user_repository.get_by_account(query.account)
    ) is None or not password_provider.verify_password(query.password, user.password):
        raise ApplicationException("帳號或是密碼錯誤。", 401)

    if not user.is_verified:
        raise ApplicationException("帳號尚未驗證，請先驗證帳號。", 401)

    access_token = token_provider.create_access_token(subject=user.account)
    return LoginOutput(
        id=user.id,
        account=user.account,
        name=user.profile.name,
        access_token=access_token,
        first_login=user.first_login,
        verified_at=user.verified_at,
    )
