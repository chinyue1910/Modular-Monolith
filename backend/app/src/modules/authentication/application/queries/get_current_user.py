from dataclasses import dataclass, field

from src.modules.authentication.application import authentication_module
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import UserRepository
from ..providers import TokenProvider


@dataclass
class GetCurrentUserQuery(Query[GenericUUID]):
    token: str = field(metadata={"description": "用戶的 token"})


@authentication_module.add_query_handler(GetCurrentUserQuery)
async def get_current_user(
    query: GetCurrentUserQuery,
    user_repository: UserRepository,
    token_provider: TokenProvider,
) -> GenericUUID:
    account = token_provider.decode_access_token(query.token)
    user = await user_repository.get_by_account(account)
    if user is None:
        raise ApplicationException("用戶不存在。", 404)
    return user.id
