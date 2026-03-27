from datetime import date, datetime
from typing import overload, override

from sqlalchemy import and_, select

from src.modules.identity.infrastructure.models import Role as RoleModel
from src.modules.identity.infrastructure.models import User as UserModel
from src.modules.iot_infra.infrastructure.models import Node as NodeModel
from src.modules.iot_infra.infrastructure.models import Plant as PlantModel
from src.seedwork.domain.exceptions import EntityNotFoundException
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import (
    Asset as AssetEntity,
    Depository as DepositoryEntity,
    InventoryRecord as InventoryRecordEntity,
)
from ....domain.repositories import AssetRepository
from ....domain.value_objects import (
    AssetStatus,
    Specification,
    FinancialInfo,
    Geolocation,
    InventoryRecordStatus,
)
from ...models import Asset as AssetModel


class SqlAlchemyAssetRepository(
    AssetRepository, SqlAlchemyGenericRepository[AssetEntity, AssetModel]
):
    orm_model: type[AssetModel] = AssetModel

    @override
    async def get_by_code(self, code: str) -> AssetEntity | None:
        stmt = select(AssetModel).where(AssetModel.code == code)
        instance = self._session.scalar(stmt)
        return await self._get_entity(instance) if instance else None

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        asset_type_id: GenericUUID | None = None,
        custodian_id: GenericUUID | None = None,
        status: AssetStatus | None = None,
        purchase_start_date: date | None = None,
        purchase_end_date: date | None = None,
        page: None = None,
        size: None = None,
    ) -> list[AssetEntity]: ...

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        asset_type_id: GenericUUID | None = None,
        custodian_id: GenericUUID | None = None,
        status: AssetStatus | None = None,
        purchase_start_date: date | None = None,
        purchase_end_date: date | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> tuple[int, list[AssetEntity]]: ...

    @override
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        asset_type_id: GenericUUID | None = None,
        custodian_id: GenericUUID | None = None,
        status: AssetStatus | None = None,
        purchase_start_date: date | None = None,
        purchase_end_date: date | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[AssetEntity] | tuple[int, list[AssetEntity]]:
        stmt = select(AssetModel).where(AssetModel.depository.has(NodeModel.plant_id == plant_id))

        if asset_type_id is not None:
            stmt = stmt.where(AssetModel.asset_type_id == asset_type_id)

        if custodian_id is not None:
            stmt = stmt.where(AssetModel.custodian_id == custodian_id)

        if status is not None:
            stmt = stmt.where(AssetModel.status == status)

        if purchase_start_date is not None:
            stmt = stmt.where(AssetModel.purchase_date >= purchase_start_date)

        if purchase_end_date is not None:
            stmt = stmt.where(AssetModel.purchase_date <= purchase_end_date)

        if page is not None and size is not None:
            stmt = stmt.offset((page - 1) * size).limit(size)
        instance = self._session.scalars(stmt)
        return [await self._get_entity(instance) for instance in instance]

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        asset_type_id: GenericUUID | None = None,
        custodian_id: GenericUUID | None = None,
        status: AssetStatus | None = None,
        purchase_start_date: date | None = None,
        purchase_end_date: date | None = None,
        page: None = None,
        size: None = None,
    ) -> list[AssetEntity]: ...

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        asset_type_id: GenericUUID | None = None,
        custodian_id: GenericUUID | None = None,
        status: AssetStatus | None = None,
        purchase_start_date: date | None = None,
        purchase_end_date: date | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> tuple[int, list[AssetEntity]]: ...

    @override
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        asset_type_id: GenericUUID | None = None,
        custodian_id: GenericUUID | None = None,
        status: AssetStatus | None = None,
        purchase_start_date: date | None = None,
        purchase_end_date: date | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[AssetEntity] | tuple[int, list[AssetEntity]]:
        stmt = (
            select(AssetModel)
            .join(AssetModel.depository)
            .join(NodeModel.plant)
            .join(PlantModel.roles)
            .where(RoleModel.users.any(UserModel.id == user_id), RoleModel.active.is_(True))
        )

        if asset_type_id is not None:
            stmt = stmt.where(AssetModel.asset_type_id == asset_type_id)

        if custodian_id is not None:
            stmt = stmt.where(AssetModel.custodian_id == custodian_id)

        if status is not None:
            stmt = stmt.where(AssetModel.status == status)

        if purchase_start_date is not None:
            stmt = stmt.where(AssetModel.purchase_date >= purchase_start_date)

        if purchase_end_date is not None:
            stmt = stmt.where(AssetModel.purchase_date <= purchase_end_date)

        if page is not None and size is not None:
            stmt = stmt.offset((page - 1) * size).limit(size)
        instance = self._session.scalars(stmt)
        return [await self._get_entity(instance) for instance in instance]

    @override
    async def _entity_to_model(self, entity: AssetEntity) -> AssetModel:
        if (instance := self._session.get(AssetModel, entity.id)) is None:
            raise EntityNotFoundException(self.__class__.__name__, entity_id=entity.id)
        return instance

    @override
    async def _model_to_entity(self, model: AssetModel) -> AssetEntity:
        return AssetEntity(
            id=GenericUUID(model.id.hex),
            code=model.code,
            asset_type_id=GenericUUID(model.asset_type_id.hex),
            status=AssetStatus(model.status),
            name=model.name,
            specification=Specification(
                vendor=model.vendor,
                model=model.model,
                serial_number=model.serial_number,
            ),
            financial_info=FinancialInfo(
                purchase_price=model.purchase_price,
                useful_life=model.useful_life,
            ),
            geolocation=Geolocation(
                longitude=model.longitude,
                latitude=model.latitude,
            ),
            custodian_id=GenericUUID(model.custodian_id.hex),
            depository=DepositoryEntity(id=GenericUUID(model.depository_id.hex)),
            remark=model.remark,
            picture_ids=[GenericUUID(picture.id.hex) for picture in model.pictures],
            inventory_records=[
                InventoryRecordEntity(
                    id=GenericUUID(inventory_record.id.hex),
                    completed_at=inventory_record.completed_at,
                    status=InventoryRecordStatus(inventory_record.status),
                    stocktaker_id=GenericUUID(inventory_record.inventory.stocktaker_id.hex),
                    depository=DepositoryEntity(
                        id=GenericUUID(inventory_record.asset.depository_id.hex)
                    ),
                )
                for inventory_record in model.inventory_records
                if inventory_record.asset is not None
            ],
        )
