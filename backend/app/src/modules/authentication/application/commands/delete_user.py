from dataclasses import dataclass


from src.modules.shared.application.providers import EventBusProvider
from src.modules.shared.domain.value_objects import UserId
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.events import UserDeletedEvent
from ...domain.repositories import UserRepository


@dataclass
class DeleteUserCommand(Command):
    user_id: UserId
    current_user_id: UserId


async def delete_user(
    command: DeleteUserCommand,
    user_repository: UserRepository,
    event_bus: EventBusProvider,
):
    descendants = await user_repository.get_descendants(
        entity_id=command.current_user_id, include_self=True
    )
    user = next((user for user in descendants if user.id == command.user_id), None)
    if user is None:
        raise ApplicationException(message="無權限查看該使用者的資訊", status_code=403)

    current_user = next(
        descendant for descendant in descendants if descendant.id == command.current_user_id
    )
    if user.created_by_id == command.current_user_id and current_user.is_root:
        raise ApplicationException(message="無法刪除管理者。", status_code=400)

    children = [
        descendant for descendant in descendants if descendant.created_by_id == command.user_id
    ]
    for child in children:
        child.created_by_id = user.created_by_id
    await user_repository.persist_all()
    await user_repository.remove(user)

    await event_bus.publish_event(
        UserDeletedEvent(
            user_ids=[child.id for child in children],
            role_ids=user.created_role_ids,
            original_created_by_id=user.id,
            new_created_by_id=user.created_by_id,
        )
    )
