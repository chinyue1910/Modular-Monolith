from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.time_of_use.application import time_of_use_module
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..dtos import NodeDto


@dataclass
class SetModuleNodeCommand(Command):
    node_ids: list[GenericUUID] = field(metadata={"description": "節點ID列表"})


@time_of_use_module.add(SetModuleNodeCommand)
async def set_module_node(
    command: SetModuleNodeCommand,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
):
    current_user = await oauth2_provider.get_current_user()
    plant = await access_policy_service.can_access_plant(
        plant_id=query.plant_id, current_user_id=current_user.id
    )
    
    return [NodeDto(**powermeter.to_dict()) for powermeter in plant.powermeters]
