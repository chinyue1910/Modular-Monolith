from dataclasses import asdict, dataclass, field

from src.modules.shared.domain.registries import PermissionRegistry
from src.modules.shared.domain.value_objects import DocumentType, PlantId, ScadaId, UserId
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.entities import Scada
from ...domain.factories import RoleFactory
from ...domain.repositories import RoleRepository
from ...domain.value_objects import ScadaAccessPermission
from ..dtos import CreateRoleScadaInput


@dataclass
class CreateRoleCommand(Command):
    name: str
    active: bool = True
    permissions: list[str] = field(default_factory=list)
    plants: list[PlantId] = field(default_factory=list)
    documents: list[DocumentType] = field(default_factory=list)
    scadas: list[CreateRoleScadaInput] = field(default_factory=list)
    current_user_id: UserId


async def create_role(
    command: CreateRoleCommand, role_repository: RoleRepository, role_factory: RoleFactory
):
    roles = await role_repository.get_by_creator_id(command.current_user_id)
    if any(role.name == command.name for role in roles):
        raise ApplicationException(message="角色名稱已存在。", status_code=400)

    if not set(command.permissions).issubset(
        {
            f"{permission.module_item.en_name}:{permission.en_name}"
            for permission in PermissionRegistry.get_all_permission()
        }
    ):
        raise ApplicationException(message="包含未註冊的權限。", status_code=400)

    plants = {plant.id: plant for role in roles for plant in role.plants}.values()
    if not set(command.plants).issubset({plant.id for plant in plants}):
        raise ApplicationException(message="包含無權限的廠區。", status_code=400)

    documents = {docuemnt.type: docuemnt for role in roles for docuemnt in role.documents}.values()
    if not set(command.documents).issubset({document.type for document in documents}):
        raise ApplicationException(message="包含無權限的文件。", status_code=400)

    scadas: dict[ScadaId, Scada] = {}
    for role in roles:
        for scada in role.scadas:
            if scada.id not in scadas:
                scadas[scada.id] = scada
            else:
                scadas[scada.id].local = max(scadas[scada.id].local, scada.local)
                scadas[scada.id].remote = max(scadas[scada.id].remote, scada.remote)
    for scada in command.scadas:
        if scada.id not in scadas:
            raise ApplicationException(message="包含無權限的SCADA。", status_code=400)
        if scada.local > scadas[scada.id].local or scada.remote > scadas[scada.id].remote:
            raise ApplicationException(message="包含無權限的SCADA存取權限。", status_code=400)

    role = role_factory.create(
        name=command.name,
        active=command.active,
        permissions=command.permissions,
        plants=command.plants,
        documents=command.documents,
        scadas=[ScadaAccessPermission(**asdict(scada)) for scada in command.scadas],
    )
    await role_repository.add(role)
