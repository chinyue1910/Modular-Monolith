from dataclasses import dataclass, field

from src.modules.identity.application import identity_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException, NotFoundException
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.entities import Role
from ...domain.repositories import RoleRepository, UserRepository


@dataclass
class CreateRoleCommand(Command):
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


@identity_module.register_handler(CreateRoleCommand)
async def create_role(
    command: CreateRoleCommand,
    role_repository: RoleRepository,
    user_repository: UserRepository,
    current_user: CurrentUser,
):
    if (user := await user_repository.get_by_id(current_user.id)) is None:
        raise NotFoundException("使用者不存在。", 404)

    created_roles = await role_repository.get_by_creator_id(user.id)
    if any(created_role.name == command.name for created_role in created_roles):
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

    role = Role.create(
        name=command.name,
        active=command.active,
        permissions=command.permissions,
        plant_ids=command.plant_ids,
        scada_ids=command.scada_ids,
    )
    await role_repository.add(role)
