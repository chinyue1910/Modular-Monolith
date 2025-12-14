from dataclasses import dataclass, field

from src.seedwork.application.commands import Command
from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.exceptions import ApplicationException

from ...domain.services import AccessPolicyService
from ...domain.value_objects import MQTTTopic
from ...domain.repositories import PlantRepository, GatewayRepository
from ...domain.entities import Gateway


@dataclass(kw_only=True)
class CreateGatewayCommand(Command):
    client_id: str = field(metadata={"description": "The client ID of the gateway"})
    name: str = field(metadata={"description": "The name of the gateway"})
    vendor: str = field(metadata={"description": "The vendor of the gateway"})
    topic: str = field(metadata={"description": "The MQTT topic associated with the gateway"})


@iot_infra_module.add_command_handler(CreateGatewayCommand)
async def create_gateway(
    command: CreateGatewayCommand,
    plant_repository: PlantRepository,
    gateway_repository: GatewayRepository,
    access_policy_service: AccessPolicyService,
    oauth2_provider: OAuth2Provider,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    mqtt_topic = MQTTTopic(topic=command.topic)
    plant = await plant_repository.get_by_plant_uid(mqtt_topic.plant_uid)
    if plant is None:
        raise ApplicationException("指定的案場不存在", 400)
    _ = await access_policy_service.can_access_plant(plant.id, current_user.id)

    if gateway := await gateway_repository.get_by_client_id(command.client_id):
        await gateway_repository.persist(gateway)
    else:
        gateway = Gateway.create(
            client_id=command.client_id, plant_id=plant.id, name=command.name, vendor=command.vendor
        )
        await gateway_repository.add(gateway)
