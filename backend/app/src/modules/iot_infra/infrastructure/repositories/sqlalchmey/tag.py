from typing import overload

from sqlalchemy import select

from src.modules.identity.infrastructure.models import (
    Role as RoleModel,
)
from src.modules.identity.infrastructure.models import (
    User as UserModel,
)
from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Tag as TagEntity
from ....domain.repositories import TagRepository
from ...models import (
    Plant as PlantModel,
)
from ...models import (
    Tag as TagModel,
)


class SqlAlchemyTagRepository(TagRepository, SqlAlchemyGenericRepository[TagEntity, TagModel]):
    orm_model = TagModel

    @overload
    async def get_by_plant_uid(
        self,
        plant_uid: str,
        page: None = None,
        size: None = None,
    ) -> list[TagEntity]: ...

    @overload
    async def get_by_plant_uid(
        self, plant_uid: str, page: int = 1, size: int = 10
    ) -> tuple[int, list[TagEntity]]: ...

    async def get_by_plant_uid(
        self, plant_uid: str, page: int | None = None, size: int | None = None
    ) -> list[TagEntity] | tuple[int, list[TagEntity]]:
        stmt = select(TagModel).where(TagModel.plant_uid == plant_uid)

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: None = None, size: None = None
    ) -> list[TagEntity]: ...

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[TagEntity]]: ...

    async def get_by_user_id(
        self, user_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[TagEntity] | tuple[int, list[TagEntity]]:
        stmt = (
            select(TagModel)
            .join(TagModel.plant)
            .join(PlantModel.roles)
            .where(
                RoleModel.users.any(UserModel.id == user_id.hex),
                RoleModel.active.is_(True),
            )
        )

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    async def get_by_topic(self, topic: str) -> TagEntity | None:
        stmt = select(TagModel).where(TagModel.topic == topic)
        instance = self._session.scalar(stmt)
        return await self._get_entity(instance) if instance else None

    async def get_by_plant_id(self, plant_id: GenericUUID) -> list[TagEntity]:
        stmt = select(TagModel).where(TagModel.plant.has(PlantModel.id == plant_id))
        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    async def _entity_to_model(self, entity: TagEntity) -> TagModel:
        return TagModel(**entity.to_dict(exclude={"timestamp"}))

    async def _model_to_entity(self, model: TagModel) -> TagEntity:
        return TagEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            topic=model.topic,
            plant_uid=model.plant_uid,
            tag_uid=model.tag_uid,
            control=model.control,
            remark=model.remark,
            gateway_id=GenericUUID(model.gateway_id.hex) if model.gateway_id else None,
            timestamp=TimestampMetaData(created_at=model.created_at, updated_at=model.updated_at),
        )
