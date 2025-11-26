from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.application.exceptions import ApplicationException

from ...domain.entities import Node
from ...domain.repositories import NodeRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class CreateNodeCommand(Command):
    plant_id: GenericUUID = field(metadata={"description": "案場 ID"})
    name: str = field(metadata={"description": "節點名稱"})
    node_ids: list[GenericUUID] = field(metadata={"description": "群組節點 ID 列表"})

    def __post_init__(self):
        if not len(self.node_ids):
            raise ApplicationException(detail="至少需要關聯一個節點。", status_code=400)


@iot_infra_module.add(CreateNodeCommand)
async def create_node(
    command: CreateNodeCommand,
    node_repository: NodeRepository,
    access_policy_service: AccessPolicyService,
    oauth2_provider: OAuth2Provider,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    plant = await access_policy_service.can_access_plant(command.plant_id, current_user.id)

    group_nodes = await node_repository.get_by_plant_id(plant_id=plant.id)
    if not set(command.node_ids).issubset({group_node.id for group_node in group_nodes}):
        raise ApplicationException(
            detail="Some nodes do not belong to the specified plant.", status_code=400
        )

    group_node = Node.create_group_node(
        name=command.name,
        plant_id=command.plant_id,
        node_ids=command.node_ids,
        created_by_id=current_user.id,
    )
    await node_repository.add(group_node)
