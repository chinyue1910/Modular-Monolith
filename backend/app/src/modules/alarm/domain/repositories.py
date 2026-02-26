from abc import ABC, abstractmethod
from typing import overload
from datetime import datetime

from src.seedwork.domain.repositories import GenericRepository
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID

from .entities import AlertRule, AlertRecord, Plant
from .value_objects import AlertSeverity


class PlantRepository(GenericRepository[Plant], ABC):
    @abstractmethod
    async def get_by_user_id(self, user_id: GenericUUID) -> list[Plant]:
        raise NotImplementedError()


class AlertRecordRepository(GenericRepository[AlertRecord], ABC):
    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        alert_severity: list[AlertSeverity] | None = None,
        device_ids: list[GenericUUID] | None = None,
        acked_status: bool | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[AlertRecord]: ...

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        alert_severity: list[AlertSeverity] | None = None,
        device_ids: list[GenericUUID] | None = None,
        acked_status: bool | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[AlertRecord]]: ...

    @abstractmethod
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        alert_severity: list[AlertSeverity] | None = None,
        device_ids: list[GenericUUID] | None = None,
        acked_status: bool | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[AlertRecord] | tuple[int, list[AlertRecord]]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        alert_severity: list[AlertSeverity] | None = None,
        device_ids: list[GenericUUID] | None = None,
        acked_status: bool | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[AlertRecord]: ...

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        alert_severity: list[AlertSeverity] | None = None,
        device_ids: list[GenericUUID] | None = None,
        acked_status: bool | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[AlertRecord]]: ...

    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        alert_severity: list[AlertSeverity] | None = None,
        device_ids: list[GenericUUID] | None = None,
        acked_status: bool | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[AlertRecord] | tuple[int, list[AlertRecord]]:
        raise NotImplementedError()


class AlertRuleRepository(GenericRepository[AlertRule], ABC):
    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_types: list[DeviceTypeEnum] | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[AlertRule]: ...

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_types: list[DeviceTypeEnum] | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[AlertRule]]: ...

    @abstractmethod
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_types: list[DeviceTypeEnum] | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[AlertRule] | tuple[int, list[AlertRule]]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        device_types: list[DeviceTypeEnum] | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[AlertRule]: ...

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        device_types: list[DeviceTypeEnum] | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[AlertRule]]: ...

    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        device_types: list[DeviceTypeEnum] | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[AlertRule] | tuple[int, list[AlertRule]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_sensor_tag_latest_values(
        self, sensor_tag_ids: list[GenericUUID]
    ) -> dict[GenericUUID, list[float | None]]:
        raise NotImplementedError()
