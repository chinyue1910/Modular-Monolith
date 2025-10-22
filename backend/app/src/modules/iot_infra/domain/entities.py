from dataclasses import dataclass, field
from datetime import datetime

from src.seedwork.domain.entities import AggregateRoot, Entity
from src.seedwork.domain.value_objects import GenericUUID

from .events import PlantCreatedEvent
from .value_objects import Address, Geolocation


@dataclass(kw_only=True)
class Scada(Entity):
    name: str
    active: bool
    json_setting: str | None = None
    page: str | None = None
    path: str | None = None


@dataclass(kw_only=True)
class Role(Entity):
    name: str
    module_item_permission_names: list[str] = field(default_factory=list, repr=False)

    def has_permission(self, permission_name: str) -> bool:
        return permission_name in self.module_item_permission_names


@dataclass(kw_only=True)
class User(AggregateRoot):
    name: str
    tenant_id: GenericUUID | None = None
    created_by_id: GenericUUID | None = None
    roles: list[Role] = field(default_factory=list, repr=False)

    def has_permission(self, permission_name: str) -> bool:
        return any(role.has_permission(permission_name) for role in self.roles)


@dataclass(kw_only=True)
class Tag(Entity):
    name: str | None
    topic: str
    control: bool
    remark: str | None = None
    plant_uid: str
    gateway_id: GenericUUID


@dataclass(kw_only=True)
class Node(AggregateRoot):
    name: str
    remark: str | None = None
    tags: list[Tag] = field(default_factory=list, repr=False)


@dataclass(kw_only=True)
class Gateway(Entity):
    name: str
    vendor: str | None = None
    description: str | None = None
    client_id: str | None = None
    ip: str | None = None


@dataclass(kw_only=True)
class Plant(AggregateRoot):
    plant_uid: str
    tenant_id: GenericUUID
    name: str
    address: Address
    location: Geolocation
    created_at: datetime = field(default_factory=datetime.now)
    created_by_id: GenericUUID | None = None
    node_ids: list[GenericUUID] = field(default_factory=list, repr=False)
    gateways: list[Gateway] = field(default_factory=list, repr=False)
    remark: str | None = None

    @staticmethod
    def create(
        plant_uid: str,
        name: str,
        tenant_id: GenericUUID,
        country: str | None = None,
        state: str | None = None,
        city: str | None = None,
        address: str | None = None,
        longitude: float | None = None,
        latitude: float | None = None,
    ) -> "Plant":
        plant = Plant(
            id=GenericUUID.next_id(),
            plant_uid=plant_uid,
            tenant_id=tenant_id,
            name=name,
            location=Geolocation(longitude=longitude, latitude=latitude),
            address=Address(country=country, state=state, city=city, address=address),
        )
        plant.register_event(PlantCreatedEvent(plant_id=plant.id))
        return plant
