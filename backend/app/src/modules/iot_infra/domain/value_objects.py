from dataclasses import dataclass

from src.seedwork.domain.value_objects import ValueObject


@dataclass(kw_only=True, frozen=True)
class Address(ValueObject):
    country: str | None = None
    state: str | None = None
    city: str | None = None
    address: str | None = None


@dataclass(kw_only=True, frozen=True)
class Geolocation(ValueObject):
    longitude: float | None = None
    latitude: float | None = None

    def __post_init__(self):
        if self.longitude is not None and not (-180 <= self.longitude <= 180):
            raise ValueError("Longitude must be between -180 and 180.")
        if self.latitude is not None and not (-90 <= self.latitude <= 90):
            raise ValueError("Latitude must be between -90 and 90.")
