from dataclasses import dataclass, field
from datetime import datetime
import re

from src.seedwork.domain.value_objects import ValueObject


@dataclass(kw_only=True, frozen=True)
class Address(ValueObject):
    country: str | None = field(default=None, metadata={"description": "Country"})
    state: str | None = field(default=None, metadata={"description": "State or Province"})
    city: str | None = field(default=None, metadata={"description": "City"})
    address: str | None = field(default=None, metadata={"description": "Street Address"})


@dataclass(kw_only=True, frozen=True)
class Geolocation(ValueObject):
    longitude: float | None = field(default=None, metadata={"description": "Longitude"})
    latitude: float | None = field(default=None, metadata={"description": "Latitude"})

    def __post_init__(self):
        if self.longitude is not None and not (-180 <= self.longitude <= 180):
            raise ValueError("Longitude must be between -180 and 180.")
        if self.latitude is not None and not (-90 <= self.latitude <= 90):
            raise ValueError("Latitude must be between -90 and 90.")


@dataclass(kw_only=True, frozen=True)
class MQTTTopic(ValueObject):
    TOPIC_REGEX: str = field(default=r"^([\w-]+)/([\w-]+)/([\w-]+)$", init=False)

    topic: str = field(metadata={"description": "The MQTT topic string"})

    def __post_init__(self):
        if not re.match(self.TOPIC_REGEX, self.topic):
            raise ValueError("Invalid MQTT topic format.")

    @property
    def plant_uid(self) -> str:
        match = re.match(self.TOPIC_REGEX, self.topic)
        if match:
            return match.group(1)
        raise ValueError("Invalid MQTT topic format.")

    @property
    def sensor_tag_uid(self) -> str:
        match = re.match(self.TOPIC_REGEX, self.topic)
        if match:
            return match.group(2)
        raise ValueError("Invalid MQTT topic format.")

    @property
    def data_type(self) -> str:
        match = re.match(self.TOPIC_REGEX, self.topic)
        if match:
            return match.group(3)
        raise ValueError("Invalid MQTT topic format.")


@dataclass(kw_only=True, frozen=True)
class UiRoute(ValueObject):
    page: str = field(metadata={"description": "The UI page name"})
    path: str = field(metadata={"description": "The UI route path"})


@dataclass(kw_only=True, frozen=True)
class TimeSeries(ValueObject):
    timestamp: datetime = field(metadata={"description": "The timestamp of the time series data"})
    value: float = field(metadata={"description": "The value of the time series data"})
