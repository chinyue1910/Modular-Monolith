from src.modules.authentication.domain.events import PermissionChangedEvent
from src.modules.iot_infra.application import iot_infra_module

from ...domain.events import PlantCreatedEvent
from ...domain.repositories import PlantRepository, UserRepository


@iot_infra_module.handler(PlantCreatedEvent)
async def plant_created(
    event: PlantCreatedEvent, plant_repository: PlantRepository, user_repository: UserRepository
) -> None:
    plant = await plant_repository.get_by_id(event.plant_id)
    if plant is None:
        return

    tenant_users = await user_repository.get_by_tenant_id(event.plant_id, skip_filter=True)

    PLANT_SETTING_CREATE_PERMISSION = "plant_setting:create_plant"

    tmp_user = next((user for user in tenant_users if user.id == plant.created_by_id), None)
    while tmp_user:
        if tmp_user.has_permission(PLANT_SETTING_CREATE_PERMISSION):
            plant.attach_roles(
                [
                    role
                    for role in tmp_user.roles
                    if role.has_permission(PLANT_SETTING_CREATE_PERMISSION)
                ]
            )
            tmp_user.register_event(PermissionChangedEvent(user_id=tmp_user.id))

        tmp_user = next((user for user in tenant_users if user.id == tmp_user.created_by_id), None)
    await plant_repository.persist(plant)
