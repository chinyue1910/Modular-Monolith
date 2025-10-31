from src.modules.iot_infra.domain.events import PlantDeletedEvent
from src.modules.identity.application import identity_module

from ...domain.events import PermissionChangedEvent
from ...domain.repositories import UserRepository


@identity_module.handler(PlantDeletedEvent)
async def plant_deleted(event: PlantDeletedEvent, user_repository: UserRepository) -> None:
    users = await user_repository.get_by_plant_id(event.plant_id)
    for user in users:
        user.register_event(PermissionChangedEvent(user_id=user.id))
