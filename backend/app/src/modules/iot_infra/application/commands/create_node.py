from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.application.exceptions import ApplicationException

from ...domain.entities import Node
from ...domain.repositories import NodeRepository, SensorTagRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class CreateNodeCommand(Command):
    plant_id: GenericUUID = field(metadata={"description": "The ID of the plant"})
    name: str = field(metadata={"description": "The name of the node"})
    remark: str | None = field(
        default=None, metadata={"description": "Optional remark for the node"}
    )
    sensor_tag_ids: list[GenericUUID] = field(
        metadata={"description": "List of sensor_tag IDs associated with the node"}
    )
    node_ids: list[GenericUUID] = field(
        metadata={"description": "List of node IDs associated with the node"}
    )

    def __post_init__(self):
        if not len(self.sensor_tag_ids + self.node_ids):
            raise ApplicationException(
                detail="At least one sensor_tag or node must be associated with the node.", status_code=400
            )


@iot_infra_module.add(CreateNodeCommand)
async def create_node(
    command: CreateNodeCommand,
    node_repository: NodeRepository,
    sensor_tag_repository: SensorTagRepository,
    access_policy_service: AccessPolicyService,
    oauth2_provider: OAuth2Provider,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    plant = await access_policy_service.can_access_plant(command.plant_id, current_user.id)
    sensor_tags = await sensor_tag_repository.get_by_plant_uid(plant_uid=plant.plant_uid)
    if not set(command.sensor_tag_ids).issubset({sensor_tag.id for sensor_tag in sensor_tags}):
        raise ApplicationException(
            detail="Some sensor_tags do not belong to the specified plant.", status_code=400
        )

    nodes = await node_repository.get_by_plant_id(plant_id=plant.id)
    if not set(command.node_ids).issubset({node.id for node in nodes}):
        raise ApplicationException(
            detail="Some nodes do not belong to the specified plant.", status_code=400
        )

    node = Node.create(
        name=command.name,
        plant_id=command.plant_id,
        sensor_tag_ids=command.sensor_tag_ids,
        node_ids=command.node_ids,
        remark=command.remark,
        created_by_id=current_user.id,
    )
    await node_repository.add(node)
