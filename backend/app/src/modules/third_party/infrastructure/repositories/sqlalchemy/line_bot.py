from dataclasses import asdict
from typing import overload

from sqlalchemy import select, and_

from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import LineBot as LineBotEntity
from ....domain.value_object import Credentials
from ....domain.repositories import LineBotRepository
from ...models import LineBot as LineBotModel
from ...models import Role as RoleModel
from ...models import User as UserModel
from ...models import Plant as PlantModel


class SqlAlchemyLineBotRepository(
    LineBotRepository, SqlAlchemyGenericRepository[LineBotEntity, LineBotModel]
):
    orm_model = LineBotModel

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: None = None, size: None = None
    ) -> list[LineBotEntity]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[LineBotEntity]]:
        raise NotImplementedError()

    async def get_by_user_id(
        self, user_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[LineBotEntity] | tuple[int, list[LineBotEntity]]:
        stmt = (
            select(LineBotModel)
            .join(LineBotModel.plants)
            .where(
                PlantModel.roles.any(
                    and_(RoleModel.users.any(UserModel.id == user_id), RoleModel.active.is_(True))
                )
            )
        )
        if page is not None and size is not None:
            total, instances = await self._paginate(stmt, page, size)
            entities = [await self._get_entity(instance) for instance in instances]
            return total, entities
        else:
            instances = self._session.scalars(stmt).all()
            entities = [await self._get_entity(instance) for instance in instances]
            return entities

    async def __entity_to_model(self, entity: LineBotEntity) -> LineBotModel:
        stmt = select(PlantModel).where(PlantModel.id.in_(entity.plant_ids))
        plants = self._session.scalars(stmt).all()
        return LineBotModel(**asdict(entity), plants=plants)

    async def __model_to_entity(self, model: LineBotModel) -> LineBotEntity:
        return LineBotEntity(
            id=GenericUUID(model.id.hex),
            credentials=Credentials(
                channel_id=model.channel_id,
                channel_name=model.channel_name,
                channel_secret=model.channel_secret,
                channel_access_token=model.channel_access_token,
            ),
            verified_at=model.verified_at,
            created_by_id=GenericUUID(model.created_by_id.hex) if model.created_by_id else None,
            creator=model.creator,
            plant_ids=[GenericUUID(plant.id.hex) for plant in model.plants],
        )
