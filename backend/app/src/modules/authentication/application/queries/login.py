from dataclasses import dataclass

from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query
from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import TokenProvider


from ...domain.repositories import UserRepository
from ..dtos import LoginOutput
from ..providers import PasswordProvider


@dataclass
class LoginQuery(Query[LoginOutput]):
    account: str
    password: str


@authentication_module.handler(LoginQuery)
async def login(
    query: LoginQuery,
    user_repository: UserRepository,
    password_provider: PasswordProvider,
    token_provider: TokenProvider,
) -> LoginOutput:
    user = await user_repository.get_by_account(query.account)
    if user is None or not password_provider.verify_password(query.password, user.password):
        raise ApplicationException(message="帳號或是密碼錯誤。", status_code=401)

    if not user.is_verified:
        raise ApplicationException(message="帳號尚未驗證，請先驗證帳號。", status_code=401)

    access_token = token_provider.create_access_token(subject=user.account)
    return LoginOutput(
        id=user.id,
        account=user.account,
        name=user.name,
        access_token=access_token,
        first_login=user.first_login,
        verified_at=user.verified_at,
    )
