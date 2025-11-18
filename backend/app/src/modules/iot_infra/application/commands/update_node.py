from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.application.exceptions import ApplicationException

from ...domain.repositories import NodeRepository, SensorTagRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class UpdateNodeCommand(Command):
    node_id: GenericUUID = field(metadata={"description": "The ID of the node to be updated"})
    name: str = field(metadata={"description": "The new name of the node"})
    remark: str | None = field(metadata={"description": "The new remark of the node"}, default=None)
    sensor_tag_ids: list[GenericUUID] = field(
        metadata={"description": "List of sensor_tag IDs associated with the node"}
    )
    node_ids: list[GenericUUID] = field(
        metadata={"description": "List of child node IDs associated with the node"}
    )

    def __post_init__(self):
        if not len(self.sensor_tag_ids + self.node_ids):
            raise ApplicationException(
                detail="At least one sensor_tag or node must be associated with the node.", status_code=400
            )


@iot_infra_module.add(UpdateNodeCommand)
async def update_node(
    command: UpdateNodeCommand,
    node_repository: NodeRepository,
    sensor_tag_repository: SensorTagRepository,
    access_policy_service: AccessPolicyService,
    oauth2_provider: OAuth2Provider,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    nodes = await node_repository.get_ancestors(command.node_id, include_self=True)
    if len(set(command.node_ids) & {node.id for node in nodes}) > 0:
        raise ApplicationException(
            detail="A node cannot contain its ancestor nodes as child nodes.", status_code=400
        )

    node = await access_policy_service.can_access_node(command.node_id, current_user.id)
    sensor_tags = await sensor_tag_repository.get_by_plant_id(plant_id=node.plant_id)
    if not set(command.sensor_tag_ids).issubset({sensor_tag.id for sensor_tag in sensor_tags}):
        raise ApplicationException(
            detail="Some sensor_tags do not belong to the specified plant.", status_code=400
        )

    nodes = await node_repository.get_by_plant_id(plant_id=node.plant_id)
    if not set(command.node_ids).issubset({node.id for node in nodes}):
        raise ApplicationException(
            detail="Some nodes do not belong to the specified plant.", status_code=400
        )

    node.rename(command.name)
    node.update_remark(command.remark)
    node.sync_sensor_tags(command.sensor_tag_ids)
    node.sync_nodes(command.node_ids)
    await node_repository.persist(node)
