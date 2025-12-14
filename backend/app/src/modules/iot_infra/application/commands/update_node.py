from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import NodeRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class UpdateNodeCommand(Command):
    node_id: GenericUUID = field(metadata={"description": "The ID of the node to be updated"})
    name: str = field(metadata={"description": "The new name of the node"})
    node_ids: list[GenericUUID] = field(
        metadata={"description": "List of child node IDs associated with the node"}
    )


@iot_infra_module.add_command_handler(UpdateNodeCommand)
async def update_node(
    command: UpdateNodeCommand,
    node_repository: NodeRepository,
    access_policy_service: AccessPolicyService,
    oauth2_provider: OAuth2Provider,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    group_nodes = await node_repository.get_ancestors(command.node_id, include_self=True)
    if len(set(command.node_ids) & {group_node.id for group_node in group_nodes}) > 0:
        raise ApplicationException(
            detail="A node cannot contain its ancestor nodes as child nodes.", status_code=400
        )

    group_node = await access_policy_service.can_access_node(command.node_id, current_user.id)
    group_nodes = await node_repository.get_by_plant_id(plant_id=group_node.plant_id)
    if set(command.node_ids) - {group_node.id for group_node in group_nodes}:
        raise ApplicationException(
            detail="Some nodes do not belong to the specified plant.", status_code=400
        )

    group_node.rename(command.name)
    group_node.sync_nodes(command.node_ids)
    await node_repository.persist(group_node)
