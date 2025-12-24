from dataclasses import dataclass, field

from src.modules.authentication.application import authentication_module
from src.modules.authentication.application.providers import PasswordProvider
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query

from ...domain.repositories import UserRepository
import base64


@dataclass
class LoginWithNonceQuery(Query[str]):
    account: str = field(metadata={"description": "The account of the user"})
    password: str = field(metadata={"description": "The password of the user"})


@authentication_module.add_query_handler(LoginWithNonceQuery)
async def login_with_nonce(
    query: LoginWithNonceQuery,
    user_repository: UserRepository,
    password_provider: PasswordProvider,
) -> str:
    user = await user_repository.get_by_account(query.account)
    if user is None or not password_provider.verify_password(query.password, user.password):
        raise ApplicationException("帳號或是密碼錯誤。", 401)

    if not user.is_verified:
        raise ApplicationException("帳號尚未驗證，請先驗證帳號。", 401)

    return base64.b64encode(user.two_factor.secret.encode()).decode()
