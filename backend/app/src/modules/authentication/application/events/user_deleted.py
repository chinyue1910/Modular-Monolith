from dataclasses import asdict


from src.modules.shared.application.providers import EventBusProvider

from ...domain.events import UserDeletedEvent, UserDeleteFailedEvent
from ...domain.repositories import RoleRepository



async def user_deleted(
    event: UserDeletedEvent, role_repository: RoleRepository, event_bus: EventBusProvider
):
    try:
        roles = await role_repository.get_by_creator_id(event.original_created_by_id)
        roles = [role for role in roles if role.id not in event.role_ids]
        for role in roles:
            role.created_by_id = event.new_created_by_id
        await role_repository.persist_all()
    except Exception:
        await event_bus.publish_event(UserDeleteFailedEvent(**asdict(event)))
