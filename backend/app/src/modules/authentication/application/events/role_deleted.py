from src.modules.authentication.application import authentication_module

from ...domain.events import PermissionChangedEvent, RoleDeletedEvent
from ...domain.repositories import RoleRepository, UserRepository


@authentication_module.handler(RoleDeletedEvent)
async def role_deleted(
    event: RoleDeletedEvent,
    user_repository: UserRepository,
    role_repository: RoleRepository,
):
    roles = await role_repository.get_by_user_id(event.user_id)

    allow_permissions = {
        permission for role in roles for permission in role.module_item_permission_names
    }
    allow_plant_ids = {plant_id for role in roles for plant_id in role.scope.plant_ids}
    allow_scada_ids = {scada.id for role in roles for scada in role.scope.scadas}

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
            plant_ids = [
                plant_id for plant_id in role.scope.plant_ids if plant_id in allow_plant_ids
            ]
            scada_ids = [scada.id for scada in role.scope.scadas if scada.id in allow_scada_ids]
            role.assign_permissions(permissions)
            role.assign_scope(plant_ids=plant_ids, scada_ids=scada_ids)
            if len(permissions) != len(role.module_item_permission_names) or len(plant_ids) != len(
                role.scope.plant_ids
            ):
                role.register_event(PermissionChangedEvent(user_id=descendant.id))

    await role_repository.persist_all()
