from dataclasses import dataclass, field

from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID

from ..value_objects import MQTTTopic


@dataclass(kw_only=True)
class SensorTag(AggregateRoot):
    name: str = field(metadata={"description": "SensorTag name"})
    data_type: str | None = field(
        default=None, metadata={"description": "Data type of the sensor_tag"}
    )
    topic: MQTTTopic = field(metadata={"description": "SensorTag topic"})
    control: bool | None = field(
        default=None, metadata={"description": "Is control enabled for the sensor_tag"}
    )
    plant_uid: str = field(metadata={"description": "Plant UID associated with the sensor_tag"})
    gateway_id: GenericUUID = field(metadata={"description": "ID of the associated gateway"})
    timestamp: TimestampMetaData = field(
        default_factory=TimestampMetaData, metadata={"description": "Timestamp metadata"}
    )

    def rename(self, new_name: str) -> None:
        self.name = new_name

    def enable_control(self) -> None:
        self.control = True

    def disable_control(self) -> None:
        self.control = False

    def attach_device(self, data_type: str) -> None:
        self.data_type = data_type

    def detach_from_device(self) -> None:
        self.data_type = None

    @staticmethod
    def create(topic: str, gateway_id: GenericUUID) -> "SensorTag":
        mqtt_topic = MQTTTopic(topic=topic)
        sensor_tag = SensorTag(
            name=mqtt_topic.data_type,
            plant_uid=mqtt_topic.plant_uid,
            topic=mqtt_topic,
            gateway_id=gateway_id,
        )
        return sensor_tag
