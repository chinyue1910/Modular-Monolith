from dataclasses import dataclass, field


from src.modules.shared.domain.registries import DocumentRegistry, PermissionRegistry
from src.modules.shared.domain.value_objects import (
    DocumentType,
    PermissionName,
    PlantId,
    RoleId,
    ScadaId,
    UserId,
)
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.entities import Plant, Scada
from ...domain.repositories import RoleRepository
from ..dtos import CreateRoleScadaInput


@dataclass
class UpdateRoleCommand(Command):
    role_id: RoleId
    name: str
    active: bool = True
    permissions: list[str] = field(default_factory=list)
    plants: list[PlantId] = field(default_factory=list)
    documents: list[DocumentType] = field(default_factory=list)
    scadas: list[CreateRoleScadaInput] = field(default_factory=list)
    current_user_id: UserId



async def update_role(command: UpdateRoleCommand, role_repository: RoleRepository):
    roles = await role_repository.get_by_creator_id(command.current_user_id)
    role = next((role for role in roles if role.id == command.role_id), None)
    if not role:
        raise ApplicationException(message="找不到角色。", status_code=404)

    if any(role.name == command.name for role in roles if role.id != command.role_id):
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

    role.name = command.name
    role.active = command.active
    role.module_item_permission_names = [
        PermissionName(permission) for permission in command.permissions
    ]
    role.plants = [Plant(id=plant_id) for plant_id in command.plants]
    role.documents = [
        DocumentRegistry.get_by_type(document_type) for document_type in command.documents
    ]
    role.scadas = [
        Scada(
            id=scada.id,
            local=scada.local,
            remote=scada.remote,
        )
        for scada in command.scadas
    ]

    await role_repository.persist(role)
