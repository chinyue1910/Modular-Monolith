from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.entities import SensorTag
from ...domain.repositories import GatewayRepository, PlantRepository, SensorTagRepository
from ...domain.services import AccessPolicyService
from ...domain.value_objects import MQTTTopic


@dataclass(kw_only=True)
class CreateSensorTagCommand(Command):
    client_id: str = field(metadata={"description": "The client ID of the gateway"})
    topic: str = field(metadata={"description": "The MQTT topic associated with the sensor_tag"})


@iot_infra_module.add_command_handler(CreateSensorTagCommand)
async def create_sensor_tag(
    command: CreateSensorTagCommand,
    plant_repository: PlantRepository,
    gateway_repository: GatewayRepository,
    sensor_tag_repository: SensorTagRepository,
    access_policy_service: AccessPolicyService,
    oauth2_provider: OAuth2Provider,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    mqtt_topic = MQTTTopic(topic=command.topic)
    plant = await plant_repository.get_by_plant_uid(mqtt_topic.plant_uid)
    if plant is None:
        raise ApplicationException("指定的案場不存在", 400)
    _ = await access_policy_service.can_access_plant(plant.id, current_user.id)

    gateway = await gateway_repository.get_by_client_id(command.client_id)
    if gateway is None:
        return

    sensor_tag = await sensor_tag_repository.get_by_topic(command.topic)
    if sensor_tag is None:
        sensor_tag = SensorTag.create(
            name=mqtt_topic.data_type, topic=command.topic, gateway_id=gateway.id
        )
        await sensor_tag_repository.add(sensor_tag)
