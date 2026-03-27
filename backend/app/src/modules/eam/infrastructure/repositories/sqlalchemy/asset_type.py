from typing import override

from sqlalchemy import select

from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import AssetType as AssetTypeEntity
from ....domain.repositories import AssetTypeRepository
from ...models.sqlalchemy import AssetType as AssetTypeModel


class SqlAlchemyAssetTypeRepository(
    AssetTypeRepository, SqlAlchemyGenericRepository[AssetTypeEntity, AssetTypeModel]
):
    orm_model: type[AssetTypeModel] = AssetTypeModel

    @override
    async def get_by_name(self, name: str) -> AssetTypeEntity | None:
        stmt = select(AssetTypeModel).where(AssetTypeModel.name == name)
        instance = self._session.scalar(stmt)
        return await self._get_entity(instance) if instance else None

    @override
    async def _entity_to_model(self, entity: AssetTypeEntity) -> AssetTypeModel:
        return AssetTypeModel(id=entity.id, name=entity.name)

    @override
    async def _model_to_entity(self, model: AssetTypeModel) -> AssetTypeEntity:
        return AssetTypeEntity(id=GenericUUID(model.id.hex), name=model.name)
