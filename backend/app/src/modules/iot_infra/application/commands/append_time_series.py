from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException

from ...domain.repositories import PlantRepository, SensorTagRepository
from ...domain.services import AccessPolicyService
from ...domain.value_objects import MQTTTopic


@dataclass(kw_only=True)
class AppendTimeSeriesCommand(Command):
    timestamp: int = field(metadata={"description": "The timestamp of the time series data"})
    topic: str = field(metadata={"description": "The MQTT topic associated with the sensor_tag"})
    value: float = field(metadata={"description": "The value of the time series data"})


@iot_infra_module.add(AppendTimeSeriesCommand)
async def append_time_series(
    command: AppendTimeSeriesCommand,
    plant_repository: PlantRepository,
    sensor_tag_repository: SensorTagRepository,
    access_policy_service: AccessPolicyService,
    oauth2_provider: OAuth2Provider,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    mqtt_topic = MQTTTopic(topic=command.topic)
    plant = await plant_repository.get_by_plant_uid(mqtt_topic.plant_uid)
    if plant is None:
        raise ApplicationException("指定的案場不存在", 400)
    await access_policy_service.can_access_plant(plant.id, current_user.id)

    sensor_tag = await sensor_tag_repository.get_by_topic(command.topic)
    if sensor_tag is None:
        return

    sensor_tag.append_time_series(command.timestamp, command.value)
    await sensor_tag_repository.persist(sensor_tag)
