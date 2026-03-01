from abc import ABC, abstractmethod
from typing import Literal, overload
from datetime import datetime

from src.seedwork.domain.repositories import GenericRepository
from src.seedwork.domain.value_objects import GenericUUID, DeviceTypeEnum

from .entities import Gateway, Node, Plant, Scada, ScadaModule, SensorTag, Device


class PlantRepository(GenericRepository[Plant], ABC):
    @abstractmethod
    async def get_by_plant_uid(self, plant_uid: str, skip_filter: bool = False) -> Plant | None:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        page: None = None,
        size: None = None,
        skip_filter: bool = False,
    ) -> list[Plant]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        page: int = 1,
        size: int = 10,
        skip_filter: bool = False,
    ) -> tuple[int, list[Plant]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        page: int | None = None,
        size: int | None = None,
        skip_filter: bool = False,
    ) -> list[Plant] | tuple[int, list[Plant]]:
        raise NotImplementedError()


class GatewayRepository(GenericRepository[Gateway], ABC):
    @overload
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: None = None, size: None = None
    ) -> list[Gateway]:
        raise NotImplementedError()

    @overload
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[Gateway]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[Gateway] | tuple[int, list[Gateway]]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: None = None, size: None = None
    ) -> list[Gateway]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[Gateway]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[Gateway] | tuple[int, list[Gateway]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_client_id(self, client_id: str) -> Gateway | None:
        raise NotImplementedError()


class NodeRepository(GenericRepository[Node], ABC):
    @abstractmethod
    async def get_ancestors(self, node_id: GenericUUID, include_self: bool = False) -> list[Node]:
        raise NotImplementedError()

    @overload
    async def get_by_plant_id_with_device_type(
        self, plant_id: GenericUUID | None, device_type: str, page: None = None, size: None = None
    ) -> list[Node]:
        raise NotImplementedError()

    @overload
    async def get_by_plant_id_with_device_type(
        self, plant_id: GenericUUID | None, device_type: str, page: int = 1, size: int = 10
    ) -> tuple[int, list[Node]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_plant_id_with_device_type(
        self,
        plant_id: GenericUUID | None,
        device_type: str,
        page: int | None = None,
        size: int | None = None,
    ) -> list[Node] | tuple[int, list[Node]]:
        raise NotImplementedError()

    @overload
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: None = None, size: None = None
    ) -> list[Node]: ...

    @overload
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[Node]]: ...

    @abstractmethod
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[Node] | tuple[int, list[Node]]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: None = None, size: None = None
    ) -> list[Node]: ...

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[Node]]: ...

    @abstractmethod
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[Node] | tuple[int, list[Node]]:
        raise NotImplementedError()


class DeviceRepository(GenericRepository[Device], ABC):
    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_type: DeviceTypeEnum | None = None,
        page: None = None,
        size: None = None,
    ) -> list[Device]:
        raise NotImplementedError()

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_type: DeviceTypeEnum | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[Device]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_type: DeviceTypeEnum | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[Device] | tuple[int, list[Device]]:
        raise NotImplementedError()

    @overload
    async def get_by_node_id(
        self,
        node_id: GenericUUID,
        device_type: DeviceTypeEnum | None = None,
        page: None = None,
        size: None = None,
    ) -> list[Device]:
        raise NotImplementedError()

    @overload
    async def get_by_node_id(
        self,
        node_id: GenericUUID,
        device_type: DeviceTypeEnum | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[Device]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_node_id(
        self,
        node_id: GenericUUID,
        device_type: DeviceTypeEnum | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[Device] | tuple[int, list[Device]]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        device_type: DeviceTypeEnum | None = None,
        page: None = None,
        size: None = None,
    ) -> list[Device]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        device_type: DeviceTypeEnum | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[Device]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        device_type: DeviceTypeEnum | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[Device] | tuple[int, list[Device]]:
        raise NotImplementedError()


class SensorTagRepository(GenericRepository[SensorTag], ABC):
    @overload
    async def get_by_plant_uid(
        self, plant_uid: str, page: None = None, size: None = None
    ) -> list[SensorTag]:
        raise NotImplementedError()

    @overload
    async def get_by_plant_uid(
        self, plant_uid: str, page: int = 1, size: int = 10
    ) -> tuple[int, list[SensorTag]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_plant_uid(
        self, plant_uid: str, page: int | None = None, size: int | None = None
    ) -> list[SensorTag] | tuple[int, list[SensorTag]]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: None = None, size: None = None
    ) -> list[SensorTag]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[SensorTag]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[SensorTag] | tuple[int, list[SensorTag]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_topic(self, topic: str) -> SensorTag | None:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_plant_id(self, plant_id: GenericUUID) -> list[SensorTag]:
        raise NotImplementedError()

    @abstractmethod
    async def append_time_series(
        self, sensor_tag_id: GenericUUID, timestamp: datetime, value: float
    ) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def get_latest_values(
        self, sensor_tag_ids: list[GenericUUID], start_time: datetime, end_time: datetime
    ) -> dict[GenericUUID, dict[datetime, float | None]]:
        raise NotImplementedError()


class ScadaRepository(GenericRepository[Scada], ABC):
    @overload
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: None = None, size: None = None
    ) -> list[Scada]:
        raise NotImplementedError()

    @overload
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[Scada]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[Scada] | tuple[int, list[Scada]]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: None = None, size: None = None
    ) -> list[Scada]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[Scada]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[Scada] | tuple[int, list[Scada]]:
        raise NotImplementedError()


class ScadaModuleRepository(GenericRepository[ScadaModule], ABC): ...
