from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import CurrentUser, GenericUUID
from src.seedwork.application.exceptions import ApplicationException

from ...domain.entities import Node
from ...domain.repositories import NodeRepository, DeviceRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class CreateNodeCommand(Command):
    plant_id: GenericUUID = field(metadata={"description": "案場 ID"})
    name: str = field(metadata={"description": "節點名稱"})
    node_ids: list[GenericUUID] = field(
        default_factory=list, metadata={"description": "群組節點 ID 列表"}
    )
    device_ids: list[GenericUUID] = field(
        default_factory=list, metadata={"description": "設備 ID 列表"}
    )


@iot_infra_module.register_handler(CreateNodeCommand)
async def create_node(
    command: CreateNodeCommand,
    node_repository: NodeRepository,
    device_repository: DeviceRepository,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
) -> None:
    plant = await access_policy_service.can_access_plant(command.plant_id, current_user.id)

    group_nodes = await node_repository.get_by_plant_id(plant.id)
    if set(command.node_ids) - {group_node.id for group_node in group_nodes}:
        raise ApplicationException(detail="部分節點不屬於指定的案場。", status_code=400)

    devices = await device_repository.get_by_plant_id(plant.id)
    if set(command.device_ids) - {device.id for device in devices}:
        raise ApplicationException(detail="部分設備不屬於指定的案場。", status_code=400)

    group_node = Node.create(
        name=command.name,
        plant_id=command.plant_id,
        node_ids=command.node_ids,
        device_ids=command.device_ids,
    )
    await node_repository.add(group_node)
