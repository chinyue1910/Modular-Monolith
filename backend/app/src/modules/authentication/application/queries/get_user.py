from dataclasses import dataclass



from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query

from ...domain.repositories import UserRepository
from ..assemblers import UserAssembler
from ..dtos import UserDto


@dataclass
class GetUserQuery(Query[UserDto]):
    user_id: UserId
    current_user_id: UserId



async def get_user(
    query: GetUserQuery, user_repository: UserRepository, user_assembler: UserAssembler
) -> UserDto:
    descendants = await user_repository.get_descendants(query.current_user_id)
    user = next((descendant for descendant in descendants if descendant.id == query.user_id), None)
    if user is None:
        raise ApplicationException(message="無權限查看該使用者的資訊", status_code=403)

    return user_assembler.to_dto(user)
