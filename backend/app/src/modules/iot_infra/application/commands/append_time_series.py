from dataclasses import dataclass, field
from datetime import datetime

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import CurrentUser

from ...domain.entities import SensorTag
from ...domain.repositories import GatewayRepository, PlantRepository, SensorTagRepository
from ...domain.services import AccessPolicyService
from ...domain.value_objects import MQTTTopic


@dataclass(kw_only=True)
class AppendTimeSeriesCommand(Command):
    client_id: str = field(metadata={"description": "The client ID of the gateway"})
    topic: str = field(metadata={"description": "The MQTT topic associated with the sensor_tag"})
    timestamp: datetime = field(metadata={"description": "The timestamp of the time series"})
    value: float = field(metadata={"description": "The value of the time series"})

    def __post_init__(self):
        self.timestamp = self.timestamp.replace(second=0, microsecond=0)


@iot_infra_module.register_handler(AppendTimeSeriesCommand)
async def append_time_series(
    command: AppendTimeSeriesCommand,
    plant_repository: PlantRepository,
    gateway_repository: GatewayRepository,
    sensor_tag_repository: SensorTagRepository,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
) -> None:
    mqtt_topic = MQTTTopic(topic=command.topic)
    plant = await plant_repository.get_by_plant_uid(mqtt_topic.plant_uid)
    if plant is None:
        raise ApplicationException("指定的案場不存在", 400)
    _ = await access_policy_service.can_access_plant(plant.id, current_user.id)

    if (gateway := await gateway_repository.get_by_client_id(command.client_id)) is None:
        return

    if (sensor_tag := await sensor_tag_repository.get_by_topic(command.topic)) is None:
        sensor_tag = SensorTag.create(topic=command.topic, gateway_id=gateway.id)
        await sensor_tag_repository.add(sensor_tag)

    await sensor_tag_repository.append_time_series(sensor_tag.id, command.timestamp, command.value)
