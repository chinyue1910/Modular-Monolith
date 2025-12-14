from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import NodeRepository
from ...domain.services import AccessPolicyService


@dataclass
class DeleteNodeCommand(Command):
    node_id: GenericUUID = field(metadata={"description": "The ID of the node to be deleted"})


@iot_infra_module.add_command_handler(DeleteNodeCommand)
async def delete_node(
    command: DeleteNodeCommand,
    node_repository: NodeRepository,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    group_node = await access_policy_service.can_access_node(
        node_id=command.node_id, current_user_id=current_user.id
    )

    parent_node = (
        await node_repository.get_by_id(group_node.parent_id) if group_node.parent_id else None
    )
    children = await node_repository.get_by_ids(group_node.node_ids)
    for child in children:
        child.parent_id = parent_node.id if parent_node else None

    await node_repository.persist_all()
    await node_repository.remove(group_node)
