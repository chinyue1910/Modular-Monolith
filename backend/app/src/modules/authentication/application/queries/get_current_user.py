from dataclasses import dataclass, field

from src.modules.authentication.application import authentication_module
from src.seedwork.application.exceptions import NotFoundException
from src.seedwork.application.queries import Query

from ...domain.repositories import UserRepository
from ..providers import TokenProvider
from ..dtos import CurrentUserDto


@dataclass
class GetCurrentUserQuery(Query[CurrentUserDto]):
    token: str = field(metadata={"description": "用戶的 token"})


@authentication_module.register_handler(GetCurrentUserQuery)
async def get_current_user(
    query: GetCurrentUserQuery,
    user_repository: UserRepository,
    token_provider: TokenProvider,
) -> CurrentUserDto:
    account = token_provider.decode_access_token(query.token)
    if (user := await user_repository.get_by_account(account)) is None:
        raise NotFoundException("用戶不存在。", 404)
    return CurrentUserDto(
        id=user.id,
        account=user.account,
        name=user.profile.name,
        is_verified=user.is_verified,
        is_root=user.is_root,
    )
