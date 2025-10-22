from dataclasses import asdict

from sqlalchemy import select, and_

from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.database import SoftDeleteMixin
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Plant as PlantEntity
from ....domain.repositories import PlantRepository
from ...models import Plant as PlantModel
from ...models import Role as RoleModel
from ...models import User as UserModel


class SqlAlchemyPlantRepository(
    PlantRepository, SqlAlchemyGenericRepository[PlantEntity, PlantModel]
):
    async def get_by_user_id(
        self, entity_id: GenericUUID, skip_filter: bool = False
    ) -> list[PlantEntity]:
        stmt = (
            select(PlantModel)
            .where(
                PlantModel.roles.any(
                    and_(RoleModel.users.any(UserModel.id == entity_id), RoleModel.active.is_(True))
                )
            )
            .execution_options(skip_filter=skip_filter and issubclass(PlantModel, SoftDeleteMixin))
        )
        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    async def get_by_role_id(
        self, entity_id: GenericUUID, skip_filter: bool = False
    ) -> list[PlantEntity]:
        stmt = (
            select(PlantModel)
            .where(
                PlantModel.roles.any(and_(RoleModel.id == entity_id, RoleModel.active.is_(True)))
            )
            .execution_options(skip_filter=skip_filter and issubclass(PlantModel, SoftDeleteMixin))
        )
        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    async def __entity_to_model(self, entity: PlantEntity) -> PlantModel:
        return PlantModel(**asdict(entity))

    async def __model_to_entity(self, model: PlantModel) -> PlantEntity:
        return PlantEntity(**model.__dict__)
