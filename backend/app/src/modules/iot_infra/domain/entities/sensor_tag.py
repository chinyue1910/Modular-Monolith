from dataclasses import dataclass, field
from datetime import datetime

from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID

from ..value_objects import TimeSeries


@dataclass(kw_only=True)
class SensorTag(AggregateRoot):
    name: str = field(metadata={"description": "SensorTag name"})
    data_type: str | None = field(
        default=None, metadata={"description": "Data type of the sensor_tag"}
    )
    topic: str = field(metadata={"description": "SensorTag topic"})
    control: bool = field(metadata={"description": "Is control enabled for the sensor_tag"})
    plant_uid: str | None = field(
        default=None, metadata={"description": "Plant UID associated with the sensor_tag"}
    )
    sensor_tag_uid: str | None = field(
        default=None, metadata={"description": "SensorTag UID associated with the sensor_tag"}
    )
    gateway_id: GenericUUID | None = field(
        default=None, metadata={"description": "ID of the associated gateway"}
    )
    timestamp: TimestampMetaData = field(
        default_factory=TimestampMetaData, metadata={"description": "Timestamp metadata"}
    )
    time_series: list[TimeSeries] = field(
        default_factory=list, repr=False, metadata={"description": "List of time series data"}
    )

    def enable_control(self) -> None:
        self.control = True

    def disable_control(self) -> None:
        self.control = False

    def attach_device(self, data_type: str) -> None:
        self.data_type = data_type

    def detach_from_device(self) -> None:
        self.data_type = None

    def append_time_series(self, timestamp: int, value: float) -> None:
        self.time_series.append(
            TimeSeries(timestamp=datetime.fromtimestamp(timestamp), value=value)
        )

    @staticmethod
    def create(
        name: str,
        topic: str,
        control: bool,
        gateway_id: GenericUUID | None = None,
    ) -> "SensorTag":
        sensor_tag = SensorTag(
            name=name,
            topic=topic,
            control=control,
            gateway_id=gateway_id,
        )
        return sensor_tag
