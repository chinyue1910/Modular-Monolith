from dataclasses import dataclass, field
from datetime import datetime
from ipaddress import IPv4Address

from src.seedwork.domain.entities import AggregateRoot, Entity
from src.seedwork.domain.value_objects import GenericUUID

from .events import PlantCreatedEvent
from .value_objects import Address, Geolocation, UiRoute


@dataclass(kw_only=True)
class ScadaModuleItem(Entity):
    en_name: str
    zh_name: str
    image_name: str | None = None


@dataclass(kw_only=True)
class ScadaModule(AggregateRoot):
    en_name: str
    zh_name: str
    module_items: list[ScadaModuleItem] = field(default_factory=list, repr=False)


@dataclass(kw_only=True)
class Scada(AggregateRoot):
    name: str
    active: bool
    json_setting: str | None = None
    route: UiRoute
    plant_id: GenericUUID
    created_by_id: GenericUUID | None = None
    created_at: datetime = field(default_factory=datetime.now)

    def rename(self, new_name: str) -> None:
        self.name = new_name

    def activate(self) -> None:
        self.active = True

    def deactivate(self) -> None:
        self.active = False

    def update_route(self, page: str, path: str) -> None:
        self.route = UiRoute(page=page, path=path)

    def update_json_setting(self, json_setting: str | None = None) -> None:
        self.json_setting = json_setting

    @staticmethod
    def create(
        name: str,
        plant_id: GenericUUID,
        page: str,
        path: str,
        active: bool = True,
    ) -> "Scada":
        scada = Scada(
            id=GenericUUID.next_id(),
            name=name,
            route=UiRoute(page=page, path=path),
            plant_id=plant_id,
            active=active,
        )
        return scada


@dataclass(kw_only=True)
class Role(Entity):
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
class Tag(AggregateRoot):
    name: str
    topic: str
    control: bool
    remark: str | None = None
    plant_uid: str
    gateway_id: GenericUUID | None = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def enable_control(self) -> None:
        self.control = True

    def disable_control(self) -> None:
        self.control = False

    def rename(self, new_name: str) -> None:
        self.name = new_name

    def update_remark(self, remark: str | None = None) -> None:
        self.remark = remark

    @staticmethod
    def create(
        plant_uid: str,
        name: str,
        topic: str,
        control: bool,
        gateway_id: GenericUUID | None = None,
    ) -> "Tag":
        tag = Tag(
            id=GenericUUID.next_id(),
            name=name,
            topic=topic,
            control=control,
            plant_uid=plant_uid,
            gateway_id=gateway_id,
        )
        return tag


@dataclass(kw_only=True)
class Node(AggregateRoot):
    name: str
    remark: str | None = None
    plant_id: GenericUUID
    parent_id: GenericUUID | None = None
    tag_ids: list[GenericUUID] = field(default_factory=list, repr=False)
    node_ids: list[GenericUUID] = field(default_factory=list, repr=False)
    created_by_id: GenericUUID | None = None

    def rename(self, new_name: str) -> None:
        self.name = new_name

    def update_remark(self, remark: str | None = None) -> None:
        self.remark = remark

    def sync_tags(self, tag_ids: list[GenericUUID]) -> None:
        self.tag_ids = tag_ids

    def sync_nodes(self, node_ids: list[GenericUUID]) -> None:
        self.node_ids = node_ids

    @staticmethod
    def create(name: str, plant_id: GenericUUID, remark: str | None = None) -> "Node":
        node = Node(
            id=GenericUUID.next_id(),
            name=name,
            plant_id=plant_id,
            remark=remark,
        )
        return node


@dataclass(kw_only=True)
class Gateway(AggregateRoot):
    name: str
    vendor: str | None = None
    description: str | None = None
    client_id: str
    ip: IPv4Address
    plant_id: GenericUUID
    created_at: datetime = field(default_factory=datetime.now)
    tag_ids: list[GenericUUID] = field(default_factory=list, repr=False)

    def rename(self, new_name: str) -> None:
        self.name = new_name

    def update_vendor(self, vendor: str | None = None) -> None:
        self.vendor = vendor

    def update_description(self, description: str | None = None) -> None:
        self.description = description

    def update_ip(self, ip: IPv4Address) -> None:
        self.ip = ip

    @staticmethod
    def create(
        name: str,
        plant_id: GenericUUID,
        client_id: str,
        ip: IPv4Address,
    ) -> "Gateway":
        gateway = Gateway(
            id=GenericUUID.next_id(),
            name=name,
            client_id=client_id,
            ip=ip,
            plant_id=plant_id,
        )
        return gateway


@dataclass(kw_only=True)
class Plant(AggregateRoot):
    plant_uid: str
    tenant_id: GenericUUID
    name: str
    address: Address
    location: Geolocation
    created_at: datetime = field(default_factory=datetime.now)
    created_by_id: GenericUUID | None = None
    roles: list[Role] = field(default_factory=list, repr=False)
    node_ids: list[GenericUUID] = field(default_factory=list, repr=False)
    gateway_ids: list[GenericUUID] = field(default_factory=list, repr=False)
    tag_ids: list[GenericUUID] = field(default_factory=list, repr=False)
    remark: str | None = None

    def attach_roles(self, roles: list[Role]) -> None:
        self.roles.extend(roles)

    def rename(self, new_name: str) -> None:
        self.name = new_name

    def update_address(
        self,
        country: str | None = None,
        state: str | None = None,
        city: str | None = None,
        address: str | None = None,
    ) -> None:
        self.address = Address(
            country=country,
            state=state,
            city=city,
            address=address,
        )

    def update_location(
        self, longitude: float | None = None, latitude: float | None = None
    ) -> None:
        self.location = Geolocation(longitude=longitude, latitude=latitude)

    def update_remark(self, remark: str | None = None) -> None:
        self.remark = remark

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
