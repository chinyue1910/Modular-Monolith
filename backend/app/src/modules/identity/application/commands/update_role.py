from dataclasses import dataclass, field
from copy import deepcopy

from src.modules.identity.application import identity_module
from src.modules.shared.application.providers import CacheProvider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.value_objects import RoleScope
from ...domain.events import UserPermissionChangedEvent
from ...domain.repositories import RoleRepository, UserRepository
from ...domain.services import AccessPolicyService


@dataclass
class UpdateRoleCommand(Command):
    role_id: GenericUUID = field(metadata={"description": "The ID of the role to update"})
    name: str = field(metadata={"description": "The name of the role"})
    active: bool = field(default=True, metadata={"description": "Whether the role is active"})
    permissions: list[str] = field(
        default_factory=list, metadata={"description": "List of permissions"}
    )
    plant_ids: list[GenericUUID] = field(
        default_factory=list, metadata={"description": "List of plant IDs"}
    )
    scada_ids: list[GenericUUID] = field(
        default_factory=list, metadata={"description": "List of SCADA IDs"}
    )


@identity_module.register_handler(UpdateRoleCommand)
async def update_role(
    command: UpdateRoleCommand,
    user_repository: UserRepository,
    role_repository: RoleRepository,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
    cache_provider: CacheProvider,
):
    role = await access_policy_service.can_access_role(
        role_id=command.role_id, current_user_id=current_user.id
    )
    created_roles = await role_repository.get_by_creator_id(current_user.id)
    if any(
        created_role.name == command.name
        for created_role in created_roles
        if created_role.id != role.id
    ):
        raise ApplicationException("角色名稱已存在。", 400)

    roles = await role_repository.get_by_user_id(current_user.id)
    permissions = {
        permission for role in roles if role.active for permission in role.scope.permissions
    }
    plant_ids = {plant.id for role in roles if role.active for plant in role.scope.plants}
    scada_ids = {
        scada.id
        for role in roles
        if role.active
        for scada in role.scope.scadas
        if scada.plant_id in plant_ids
    }

    if set(command.permissions) - permissions:
        raise ApplicationException("包含未註冊的權限。", 400)

    if set(command.plant_ids) - plant_ids:
        raise ApplicationException("包含無權限的廠區。", 400)

    if set(command.scada_ids) - scada_ids:
        raise ApplicationException("包含無權限的SCADA。", 400)

    original_mapper: dict[str, dict[GenericUUID, RoleScope]] = {}
    users = await user_repository.get_by_role_id(role.id)
    for user in users:
        roles = await role_repository.get_by_user_id(user.id)
        original_mapper[user.account] = {role.id: role.scope for role in roles if role.active}

    role.change_name(command.name)
    role.assign_scope(command.permissions, command.plant_ids, command.scada_ids)
    if command.active:
        role.activate()
    else:
        role.deactivate()

    new_mapper = deepcopy(original_mapper)
    for account in new_mapper:
        if command.active:
            new_mapper[account][role.id] = role.scope
        else:
            del new_mapper[account][role.id]

    for user in users:
        original_permissions = {
            permission
            for scope in original_mapper[user.account].values()
            for permission in scope.permissions
        }
        original_plant_ids = {
            plant.id for scope in original_mapper[user.account].values() for plant in scope.plants
        }
        new_permissions = {
            permission
            for scope in new_mapper[user.account].values()
            for permission in scope.permissions
        }
        new_plant_ids = {
            plant.id for scope in new_mapper[user.account].values() for plant in scope.plants
        }

        if original_permissions != new_permissions or original_plant_ids != new_plant_ids:
            cache_provider.delete(f"user:{user.account}:permissions")
            user.register_event(
                UserPermissionChangedEvent(
                    aggregate_id=user.id,
                    aggregate_type=user.__class__.__name__,
                    event_type=UserPermissionChangedEvent.__name__,
                    message=f"角色 {role.id} 已更新",
                )
            )

    await role_repository.persist(role)
