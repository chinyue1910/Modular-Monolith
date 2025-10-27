from dataclasses import dataclass, field

from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.entities import Role
from ...domain.repositories import RoleRepository, PlantRepository
from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import OAuth2Provider


@dataclass
class CreateRoleCommand(Command):
    name: str
    active: bool = True
    permissions: list[str] = field(default_factory=list)
    plant_ids: list[GenericUUID] = field(default_factory=list)
    scada_ids: list[GenericUUID] = field(default_factory=list)


@authentication_module.handler(CreateRoleCommand)
async def create_role(
    command: CreateRoleCommand,
    role_repository: RoleRepository,
    plant_repository: PlantRepository,
    oauth2_provider: OAuth2Provider,
):
    current_user = await oauth2_provider.get_current_user()
    created_roles = await role_repository.get_by_creator_id(current_user.id)
    if any(role.name == command.name for role in created_roles):
        raise ApplicationException("角色名稱已存在。", 400)

    roles = await role_repository.get_by_user_id(current_user.id)
    permissions = {permission for role in roles for permission in role.module_item_permission_names}
    plant_ids = {plant_id for role in roles for plant_id in role.scope.plant_ids}
    scada_ids = {scada.id for role in roles for scada in role.scope.scadas}

    if not set(command.permissions).issubset(permissions):
        raise ApplicationException("包含未註冊的權限。", 400)

    if not set(command.plant_ids).issubset(plant_ids):
        raise ApplicationException("包含無權限的廠區。", 400)

    plants = await plant_repository.get_by_ids(command.plant_ids)
    allow_scada_ids = {scada.id for plant in plants for scada in plant.scadas}

    if not set(command.scada_ids).issubset(scada_ids & allow_scada_ids):
        raise ApplicationException("包含無權限的SCADA。", 400)

    role = Role.create(
        name=command.name,
        active=command.active,
        permissions=command.permissions,
        plant_ids=command.plant_ids,
        scada_ids=command.scada_ids,
    )
    await role_repository.add(role)
