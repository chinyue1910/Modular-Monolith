from dataclasses import dataclass, field


from src.modules.shared.domain.value_objects import RoleId, UserId
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.events import UserHierarchyPermissionsUpdatedEvent
from ...domain.repositories import UserRepository
from ...domain.value_objects import AlarmLevel


@dataclass
class UpdateUserCommand(Command):
    user_id: UserId
    name: str
    alarm_level: AlarmLevel | None = None
    role_ids: list[RoleId] = field(default_factory=list)
    current_user_id: UserId



async def update_user(command: UpdateUserCommand, user_repository: UserRepository):
    descendants = await user_repository.get_descendants(
        entity_id=command.current_user_id, include_self=True
    )
    user = next(
        (descendant for descendant in descendants if descendant.id == command.user_id), None
    )
    if user is None:
        raise ApplicationException(message="無權限查看該使用者的資訊", status_code=403)

    current_user = next(
        descendant for descendant in descendants if descendant.id == command.current_user_id
    )
    if not set(command.role_ids).issubset(
        {created_role_id for created_role_id in current_user.created_role_ids}
    ):
        raise ApplicationException(message="無權限為該帳號分配角色。", status_code=403)

    user.name = command.name
    user.alarm_level = command.alarm_level
    user.role_ids = command.role_ids
    user.register_event(UserHierarchyPermissionsUpdatedEvent(user_id=user.id))
    await user_repository.persist(user)
