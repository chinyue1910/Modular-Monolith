from dataclasses import dataclass, field
from datetime import datetime
from ipaddress import IPv4Address

from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.entities import AggregateRoot, Entity
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceCategory, DeviceTypeEnum, GenericUUID

from .events import PlantCreatedEvent
from .rules import (
    OnlyDeviceNodeCanChangeDeviceTypeRule,
    OnlyDeviceNodeCanHaveSensorTagsRule,
    OnlyGroupNodeCanHaveChildNodesRule,
)
from .value_objects import Address, Geolocation, TimeSeries, UiRoute


@dataclass(kw_only=True)
class Creator(Entity):
    name: str | None = field(default=None, metadata={"description": "The name of the creator"})


@dataclass(kw_only=True)
class ScadaModuleItem(Entity):
    en_name: str = field(metadata={"description": "English name"})
    zh_name: str = field(metadata={"description": "Chinese name"})
    image_name: str | None = field(
        default=None, metadata={"description": "The name of the image representing the module item"}
    )


@dataclass(kw_only=True)
class ScadaModule(AggregateRoot):
    en_name: str = field(metadata={"description": "English name"})
    zh_name: str = field(metadata={"description": "Chinese name"})
    module_items: list[ScadaModuleItem] = field(
        default_factory=list, repr=False, metadata={"description": "List of module items"}
    )


@dataclass(kw_only=True)
class Scada(AggregateRoot):
    name: str = field(metadata={"description": "Name of the SCADA system"})
    active: bool = field(metadata={"description": "Is the SCADA system active"})
    json_setting: str | None = field(
        default=None, metadata={"description": "JSON configuration settings for the SCADA system"}
    )
    route: UiRoute = field(metadata={"description": "UI route information for the SCADA system"})
    plant_id: GenericUUID = field(metadata={"description": "ID of the associated plant"})
    creator: Creator | None = field(
        default=None, repr=False, metadata={"description": "Creator information"}
    )
    timestamp: TimestampMetaData = field(
        default_factory=TimestampMetaData, metadata={"description": "Timestamp metadata"}
    )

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
        created_by_id: GenericUUID,
        page: str,
        path: str,
        active: bool = True,
    ) -> "Scada":
        scada = Scada(
            name=name,
            route=UiRoute(page=page, path=path),
            plant_id=plant_id,
            active=active,
            creator=Creator(id=created_by_id),
        )
        return scada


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


@dataclass(kw_only=True)
class Node(AggregateRoot):
    name: str = field(metadata={"description": "Node name"})
    device_type: DeviceCategory | None = field(metadata={"description": "Category of the device"})

    plant_id: GenericUUID = field(metadata={"description": "ID of the associated plant"})
    parent_id: GenericUUID | None = field(
        default=None, metadata={"description": "ID of the parent node"}
    )
    node_ids: list[GenericUUID] = field(
        default_factory=list, repr=False, metadata={"description": "List of child node IDs"}
    )
    sensor_tag_ids: list[GenericUUID] = field(
        default_factory=list, repr=False, metadata={"description": "List of sensor_tag IDs"}
    )
    creator: Creator | None = field(
        default=None, repr=False, metadata={"description": "Creator information"}
    )
    timestamp: TimestampMetaData = field(
        default_factory=TimestampMetaData, metadata={"description": "Timestamp metadata"}
    )

    @property
    def is_device_node(self) -> bool:
        return self.device_type is not None

    @property
    def is_group_node(self) -> bool:
        return self.device_type is None

    def rename(self, new_name: str) -> None:
        self.name = new_name

    def change_device_type(self, device_type: DeviceTypeEnum) -> None:
        self.check_rule(OnlyDeviceNodeCanChangeDeviceTypeRule(is_device_node=self.is_device_node))
        self.device_type = DeviceTypeRegistry.get_by_type(device_type)

    def sync_nodes(self, node_ids: list[GenericUUID]) -> None:
        self.check_rule(OnlyGroupNodeCanHaveChildNodesRule(is_group_node=self.is_group_node))
        self.node_ids = node_ids

    def sync_sensor_tags(self, sensor_tag_ids: list[GenericUUID]) -> None:
        self.check_rule(OnlyDeviceNodeCanHaveSensorTagsRule(is_device_node=self.is_device_node))
        self.sensor_tag_ids = sensor_tag_ids

    @staticmethod
    def create_group_node(
        name: str,
        plant_id: GenericUUID,
        node_ids: list[GenericUUID],
        created_by_id: GenericUUID,
    ) -> "Node":
        node = Node(
            name=name,
            device_type=None,
            plant_id=plant_id,
            node_ids=node_ids,
            creator=Creator(id=created_by_id),
        )
        return node

    @staticmethod
    def create_device_node(
        name: str,
        plant_id: GenericUUID,
        device_type: DeviceTypeEnum,
        sensor_tag_ids: list[GenericUUID],
        created_by_id: GenericUUID,
    ) -> "Node":
        node = Node(
            name=name,
            device_type=DeviceTypeRegistry.get_by_type(device_type),
            plant_id=plant_id,
            sensor_tag_ids=sensor_tag_ids,
            creator=Creator(id=created_by_id),
        )
        return node


@dataclass(kw_only=True)
class Gateway(AggregateRoot):
    name: str = field(metadata={"description": "Gateway name"})
    vendor: str | None = field(default=None, metadata={"description": "Vendor of the gateway"})
    description: str | None = field(
        default=None, metadata={"description": "Description of the gateway"}
    )
    client_id: str = field(metadata={"description": "Client ID of the gateway"})
    ip: IPv4Address = field(metadata={"description": "IP address of the gateway"})
    plant_id: GenericUUID = field(metadata={"description": "ID of the associated plant"})
    sensor_tag_ids: list[GenericUUID] = field(
        default_factory=list, repr=False, metadata={"description": "List of sensor_tag IDs"}
    )
    timestamp: TimestampMetaData = field(
        default_factory=TimestampMetaData, metadata={"description": "Timestamp metadata"}
    )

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
        gateway = Gateway(name=name, client_id=client_id, ip=ip, plant_id=plant_id)
        return gateway


@dataclass(kw_only=True)
class Plant(AggregateRoot):
    plant_uid: str = field(metadata={"description": "Unique identifier for the plant"})
    name: str = field(metadata={"description": "Name of the plant"})
    address: Address = field(metadata={"description": "Address of the plant"})
    location: Geolocation = field(metadata={"description": "Geolocation of the plant"})
    node_ids: list[GenericUUID] = field(
        default_factory=list, repr=False, metadata={"description": "List of node IDs"}
    )
    gateway_ids: list[GenericUUID] = field(
        default_factory=list, repr=False, metadata={"description": "List of gateway IDs"}
    )
    sensor_tag_ids: list[GenericUUID] = field(
        default_factory=list, repr=False, metadata={"description": "List of sensor_tag IDs"}
    )
    creator: Creator | None = field(
        default=None, repr=False, metadata={"description": "Creator information"}
    )
    timestamp: TimestampMetaData = field(
        default_factory=TimestampMetaData, metadata={"description": "Timestamp metadata"}
    )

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

    @staticmethod
    def create(
        plant_uid: str,
        name: str,
        created_by_id: GenericUUID,
        country: str | None = None,
        state: str | None = None,
        city: str | None = None,
        address: str | None = None,
        longitude: float | None = None,
        latitude: float | None = None,
    ) -> "Plant":
        plant = Plant(
            plant_uid=plant_uid,
            name=name,
            location=Geolocation(longitude=longitude, latitude=latitude),
            address=Address(country=country, state=state, city=city, address=address),
            creator=Creator(id=created_by_id),
        )
        plant.register_event(PlantCreatedEvent(plant_id=plant.id, created_by_id=created_by_id))
        return plant
