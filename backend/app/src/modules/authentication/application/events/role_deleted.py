from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import UnitOfWorkProvider

from ...domain.events import PermissionChangedEvent, RoleDeletedEvent
from ...domain.repositories import RoleRepository, UserRepository


@authentication_module.handler(RoleDeletedEvent)
async def role_deleted(
    event: RoleDeletedEvent,
    user_repository: UserRepository,
    role_repository: RoleRepository,
    uow_provider: UnitOfWorkProvider,
):
    roles = await role_repository.get_by_user_id(event.user_id)

    allow_permissions = {
        permission for role in roles for permission in role.module_item_permission_names
    }
    allow_plant_ids = {plant.id for role in roles for plant in role.plants}
    allow_scada_ids = {scada.id for role in roles for scada in role.scadas}

    descendants = await user_repository.get_descendants(
        event.user_id, include_self=True, skip_filter=True
    )
    for descendant in descendants:

        created_roles = await role_repository.get_by_creator_id(descendant.id)
        for role in created_roles:
            permissions = [
                permission
                for permission in role.module_item_permission_names
                if permission in allow_permissions
            ]
            plants = [plant for plant in role.plants if plant.id in allow_plant_ids]
            if len(permissions) != len(role.module_item_permission_names) or len(plants) != len(
                role.plants
            ):
                role.module_item_permission_names = permissions
                role.plants = plants
                role.register_event(PermissionChangedEvent(user_id=descendant.id))

            role.plants = [plant for plant in role.plants if plant.id in allow_plant_ids]
            role.scadas = [scada for scada in role.scadas if scada.id in allow_scada_ids]

    await role_repository.persist_all()
    await uow_provider.commit()
