from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID

from ...domain.repositories import NodeRepository, DeviceRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class UpdateNodeCommand(Command):
    node_id: GenericUUID = field(metadata={"description": "節點 ID"})
    name: str = field(metadata={"description": "節點名稱"})
    node_ids: list[GenericUUID] = field(default_factory=list, metadata={"description": "子節點 ID"})
    device_ids: list[GenericUUID] = field(default_factory=list, metadata={"description": "設備 ID"})


@iot_infra_module.register_handler(UpdateNodeCommand)
async def update_node(
    command: UpdateNodeCommand,
    node_repository: NodeRepository,
    device_repository: DeviceRepository,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
) -> None:
    group_nodes = await node_repository.get_ancestors(command.node_id, include_self=True)
    if len(set(command.node_ids) & {group_node.id for group_node in group_nodes}) > 0:
        raise ApplicationException(detail="節點不能包含其祖先節點作為子節點。", status_code=400)

    group_node = await access_policy_service.can_access_node(command.node_id, current_user.id)
    group_nodes = await node_repository.get_by_plant_id(plant_id=group_node.plant_id)
    if set(command.node_ids) - {group_node.id for group_node in group_nodes}:
        raise ApplicationException(detail="部分節點不屬於指定的案場。", status_code=400)

    devices = await device_repository.get_by_plant_id(plant_id=group_node.plant_id)
    if set(command.device_ids) - {device.id for device in devices}:
        raise ApplicationException(detail="部分設備不屬於指定的案場。", status_code=400)

    group_node.rename(command.name)
    group_node.sync(command.node_ids, command.device_ids)
    await node_repository.persist(group_node)
