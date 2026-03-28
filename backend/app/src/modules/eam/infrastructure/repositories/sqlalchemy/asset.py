from datetime import date
from typing import overload, override

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from sqlalchemy.sql import Select

from src.modules.identity.infrastructure.models import Role as RoleModel
from src.modules.identity.infrastructure.models import User as UserModel
from src.modules.iot_infra.infrastructure.models import Node as NodeModel
from src.modules.iot_infra.infrastructure.models import Plant as PlantModel
from src.modules.inventory.infrastructure.models.sqlalchemy.inventory import (
    Inventory as InventoryModel,
)
from src.modules.inventory.infrastructure.models.sqlalchemy.inventory_record import (
    InventoryRecord as InventoryRecordModel,
)
from src.modules.shared.application.providers import EmbedProvider
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import (
    Asset as AssetEntity,
)
from ....domain.entities import (
    Depository as DepositoryEntity,
)
from ....domain.entities import (
    InventoryRecord as InventoryRecordEntity,
)
from ....domain.repositories import AssetRepository
from ....domain.value_objects import (
    AssetStatus,
    FinancialInfo,
    Geolocation,
    InventoryRecordStatus,
    Specification,
)
from ...models import Asset as AssetModel, AssetPicture as AssetPictureModel


class SqlAlchemyAssetRepository(
    AssetRepository, SqlAlchemyGenericRepository[AssetEntity, AssetModel]
):
    orm_model: type[AssetModel] = AssetModel

    @property
    @override
    def _default_stmt(self) -> Select[tuple[AssetModel]]:
        return select(AssetModel).options(
            selectinload(AssetModel.pictures).load_only(AssetPictureModel.id),
            selectinload(AssetModel.inventory_records)
            .load_only(
                InventoryRecordModel.id,
                InventoryRecordModel.inventory_id,
                InventoryRecordModel.completed_at,
                InventoryRecordModel.status,
            )
            .joinedload(InventoryRecordModel.inventory)
            .load_only(InventoryModel.id, InventoryModel.stocktaker_id),
            selectinload(AssetModel.inventory_records)
            .joinedload(InventoryRecordModel.asset)
            .load_only(AssetModel.id, AssetModel.depository_id),
        )

    def __init__(self, session: Session, embed_provider: EmbedProvider):
        super().__init__(session)
        self.embed_provider: EmbedProvider = embed_provider

    @override
    async def get_by_code(self, code: str) -> AssetEntity | None:
        stmt = self._default_stmt.where(AssetModel.code == code)
        instance = self._session.scalar(stmt)
        return await self._get_entity(instance) if instance else None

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
    ) -> list[AssetEntity]: ...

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
    ) -> tuple[int, list[AssetEntity]]: ...

    @override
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
    ) -> list[AssetEntity] | tuple[int, list[AssetEntity]]:
        stmt = self._default_stmt.where(AssetModel.depository.has(NodeModel.plant_id == plant_id))

        if asset_type_id is not None:
            stmt = stmt.where(AssetModel.asset_type_id == asset_type_id)

        if custodian_ids is not None:
            stmt = stmt.where(AssetModel.custodian_id.in_(custodian_ids))

        if status is not None:
            stmt = stmt.where(AssetModel.status == status)

        if purchase_start_date is not None:
            stmt = stmt.where(AssetModel.purchase_date >= purchase_start_date)

        if purchase_end_date is not None:
            stmt = stmt.where(AssetModel.purchase_date <= purchase_end_date)

        if search is not None:
            stmt = stmt.where(
                AssetModel.search_vector.cosine_distance(self.embed_provider.embed(search)) < 0.3
            )

        if page is not None and size is not None:
            stmt = stmt.offset((page - 1) * size).limit(size)
        instance = self._session.scalars(stmt)
        return [await self._get_entity(instance) for instance in instance]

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
    ) -> list[AssetEntity]: ...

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
    ) -> tuple[int, list[AssetEntity]]: ...

    @override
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
    ) -> list[AssetEntity] | tuple[int, list[AssetEntity]]:
        stmt = (
            self._default_stmt.join(AssetModel.depository)
            .join(NodeModel.plant)
            .join(PlantModel.roles)
            .where(RoleModel.users.any(UserModel.id == user_id), RoleModel.active.is_(True))
        )

        if asset_type_id is not None:
            stmt = stmt.where(AssetModel.asset_type_id == asset_type_id)

        if custodian_ids is not None:
            stmt = stmt.where(AssetModel.custodian_id.in_(custodian_ids))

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
        embedding = self.embed_provider.embed(
            f"{entity.id} {entity.name} {entity.code} {entity.specification.serial_number} {entity.depository.name} {entity.financial_info.purchase_date}"
        )

        if (instance := self._session.get(AssetModel, entity.id)) is None:
            instance = AssetModel(
                id=entity.id,
                code=entity.code,
                status=entity.status,
                name=entity.name,
                vendor=entity.specification.vendor,
                model=entity.specification.model,
                serial_number=entity.specification.serial_number,
                purchase_price=entity.financial_info.purchase_price,
                useful_life=entity.financial_info.useful_life,
                longitude=entity.geolocation.longitude,
                latitude=entity.geolocation.latitude,
                remark=entity.remark,
                search_vector=embedding,
                asset_type_id=entity.asset_type_id,
                custodian_id=entity.custodian_id,
                depository_id=entity.depository.id,
                pictures=[
                    AssetPictureModel(id=picture_id) for picture_id in entity.picture_ids or []
                ],
            )
        else:
            instance.code = entity.code
            instance.status = entity.status
            instance.name = entity.name
            instance.vendor = entity.specification.vendor
            instance.model = entity.specification.model
            instance.serial_number = entity.specification.serial_number
            instance.purchase_price = entity.financial_info.purchase_price
            instance.useful_life = entity.financial_info.useful_life
            instance.longitude = entity.geolocation.longitude
            instance.latitude = entity.geolocation.latitude
            instance.remark = entity.remark
            instance.search_vector = embedding
            instance.asset_type_id = entity.asset_type_id
            instance.custodian_id = entity.custodian_id
            instance.depository_id = entity.depository.id
            instance.pictures = [
                AssetPictureModel(id=picture_id) for picture_id in entity.picture_ids or []
            ]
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
                    inventory_id=GenericUUID(inventory_record.inventory_id.hex),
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
