from typing import overload

from sqlalchemy import select, insert

from src.modules.identity.infrastructure.models import (
    Role as RoleModel,
)
from src.modules.identity.infrastructure.models import (
    User as UserModel,
)
from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import SensorTag as SensorTagEntity
from ....domain.repositories import SensorTagRepository
from ...models import (
    Plant as PlantModel,
)
from ...models import (
    SensorTag as SensorTagModel,
)
from ...models import TimeSeries as TimeSeriesModel


class SqlAlchemySensorTagRepository(
    SensorTagRepository, SqlAlchemyGenericRepository[SensorTagEntity, SensorTagModel]
):
    orm_model = SensorTagModel

    @overload
    async def get_by_plant_uid(
        self,
        plant_uid: str,
        page: None = None,
        size: None = None,
    ) -> list[SensorTagEntity]: ...

    @overload
    async def get_by_plant_uid(
        self, plant_uid: str, page: int = 1, size: int = 10
    ) -> tuple[int, list[SensorTagEntity]]: ...

    async def get_by_plant_uid(
        self, plant_uid: str, page: int | None = None, size: int | None = None
    ) -> list[SensorTagEntity] | tuple[int, list[SensorTagEntity]]:
        stmt = select(SensorTagModel).where(SensorTagModel.plant_uid == plant_uid)

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: None = None, size: None = None
    ) -> list[SensorTagEntity]: ...

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[SensorTagEntity]]: ...

    async def get_by_user_id(
        self, user_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[SensorTagEntity] | tuple[int, list[SensorTagEntity]]:
        stmt = (
            select(SensorTagModel)
            .join(SensorTagModel.plant)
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

    async def get_by_topic(self, topic: str) -> SensorTagEntity | None:
        stmt = select(SensorTagModel).where(SensorTagModel.topic == topic)
        instance = self._session.scalar(stmt)
        return await self._get_entity(instance) if instance else None

    async def get_by_plant_id(self, plant_id: GenericUUID) -> list[SensorTagEntity]:
        stmt = select(SensorTagModel).where(SensorTagModel.plant.has(PlantModel.id == plant_id))
        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    async def _entity_to_model(self, entity: SensorTagEntity) -> SensorTagModel:
        stmt = insert(TimeSeriesModel).values(
            [
                {
                    "sensor_tag_id": entity.id.hex,
                    "timestamp": time_series.timestamp,
                    "value": time_series.value,
                }
                for time_series in entity.time_series
            ]
        )
        self._session.execute(stmt)
        return SensorTagModel(**entity.to_dict(exclude={"timestamp"}))

    async def _model_to_entity(self, model: SensorTagModel) -> SensorTagEntity:
        return SensorTagEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            data_type=model.data_type,
            topic=model.topic,
            plant_uid=model.plant_uid,
            sensor_tag_uid=model.sensor_tag_uid,
            control=model.control,
            gateway_id=GenericUUID(model.gateway_id.hex) if model.gateway_id else None,
            timestamp=TimestampMetaData(created_at=model.created_at, updated_at=model.updated_at),
        )
