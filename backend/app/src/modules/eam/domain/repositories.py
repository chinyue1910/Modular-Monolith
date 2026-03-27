from abc import ABC, abstractmethod
from datetime import date
from typing import overload

from src.seedwork.domain.repositories import GenericRepository
from src.seedwork.domain.value_objects import GenericUUID

from .entities import AssetType, Asset, Custodian, Plant
from .value_objects import AssetStatus


class AssetTypeRepository(GenericRepository[AssetType], ABC):
    @abstractmethod
    async def get_by_name(self, name: str) -> AssetType | None:
        raise NotImplementedError()


class AssetRepository(GenericRepository[Asset], ABC):
    @abstractmethod
    async def get_by_code(self, code: str) -> Asset | None:
        raise NotImplementedError()

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        asset_type_id: GenericUUID | None = None,
        custodian_ids: list[GenericUUID] | None = None,
        status: AssetStatus | None = None,
        purchase_start_date: date | None = None,
        purchase_end_date: date | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[Asset]: ...

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        asset_type_id: GenericUUID | None = None,
        custodian_ids: list[GenericUUID] | None = None,
        status: AssetStatus | None = None,
        purchase_start_date: date | None = None,
        purchase_end_date: date | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> tuple[int, list[Asset]]: ...

    @abstractmethod
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        asset_type_id: GenericUUID | None = None,
        custodian_ids: list[GenericUUID] | None = None,
        status: AssetStatus | None = None,
        purchase_start_date: date | None = None,
        purchase_end_date: date | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[Asset] | tuple[int, list[Asset]]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        asset_type_id: GenericUUID | None = None,
        custodian_ids: list[GenericUUID] | None = None,
        status: AssetStatus | None = None,
        purchase_start_date: date | None = None,
        purchase_end_date: date | None = None,
        search: str | None = None,
        page: None = None,
        size: None = None,
    ) -> list[Asset]: ...

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        asset_type_id: GenericUUID | None = None,
        custodian_ids: list[GenericUUID] | None = None,
        status: AssetStatus | None = None,
        purchase_start_date: date | None = None,
        purchase_end_date: date | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> tuple[int, list[Asset]]: ...

    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        asset_type_id: GenericUUID | None = None,
        custodian_ids: list[GenericUUID] | None = None,
        status: AssetStatus | None = None,
        purchase_start_date: date | None = None,
        purchase_end_date: date | None = None,
        search: str | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[Asset] | tuple[int, list[Asset]]:
        raise NotImplementedError()


class CustodianRepository(GenericRepository[Custodian], ABC):
    @abstractmethod
    async def get_descendants(
        self, custodian_id: GenericUUID, plant_id: GenericUUID | None = None
    ) -> list[Custodian]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_plant_id(self, plant_id: GenericUUID) -> list[Custodian]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_depository_id(self, depository_id: GenericUUID) -> list[Custodian]:
        raise NotImplementedError()


class PlantRepository(GenericRepository[Plant], ABC):
    @abstractmethod
    async def get_by_depository_id(self, depository_id: GenericUUID) -> Plant | None:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_user_id(self, user_id: GenericUUID) -> list[Plant]:
        raise NotImplementedError()
