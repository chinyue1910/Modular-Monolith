from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.entities import Tag
from ...domain.repositories import GatewayRepository, PlantRepository, TagRepository
from ...domain.services import AccessPolicyService
from ...domain.value_objects import MQTTTopic


@dataclass(kw_only=True)
class CreateTagCommand(Command):
    client_id: str = field(metadata={"description": "The client ID of the gateway"})
    name: str = field(metadata={"description": "The name of the tag"})
    topic: str = field(metadata={"description": "The MQTT topic associated with the tag"})
    control: bool = field(metadata={"description": "Whether the tag has control capabilities"})


@iot_infra_module.add(CreateTagCommand)
async def create_tag(
    command: CreateTagCommand,
    plant_repository: PlantRepository,
    gateway_repository: GatewayRepository,
    tag_repository: TagRepository,
    access_policy_service: AccessPolicyService,
    oauth2_provider: OAuth2Provider,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    mqtt_topic = MQTTTopic(topic=command.topic)
    plant = await plant_repository.get_by_plant_uid(mqtt_topic.plant_uid)
    if plant is None:
        raise ApplicationException("指定的案場不存在", 400)
    await access_policy_service.can_access_plant(plant.id, current_user.id)

    if tag := await tag_repository.get_by_topic(command.topic):
        if tag.control:
            tag.enable_control()
        else:
            tag.disable_control()
        await tag_repository.persist(tag)
    else:
        gateway = await gateway_repository.get_by_client_id(command.client_id)
        tag = Tag.create(
            name=command.name,
            topic=command.topic,
            control=command.control,
            gateway_id=gateway.id if gateway else None,
        )
        await tag_repository.add(tag)
