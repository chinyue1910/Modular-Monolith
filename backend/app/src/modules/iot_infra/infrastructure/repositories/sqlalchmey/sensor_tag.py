from typing import Literal, overload, override

from sqlalchemy import select, insert
from datetime import datetime, timedelta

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
from ....domain.value_objects import MQTTTopic
from ...models import (
    Plant as PlantModel,
)
from ...models import (
    SensorTag as SensorTagModel,
)
from ...models import (
    TimeSeries as TimeSeriesModel,
)


class SqlAlchemySensorTagRepository(
    SensorTagRepository, SqlAlchemyGenericRepository[SensorTagEntity, SensorTagModel]
):
    orm_model: type[SensorTagModel] = SensorTagModel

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

    @override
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

    @override
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[SensorTagEntity] | tuple[int, list[SensorTagEntity]]:
        stmt = (
            select(SensorTagModel)
            .join(SensorTagModel.plant)
            .join(PlantModel.roles)
            .where(
                RoleModel.users.any(UserModel.id == user_id),
                RoleModel.active.is_(True),
            )
        )

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def get_by_topic(self, topic: str) -> SensorTagEntity | None:
        stmt = select(SensorTagModel).where(SensorTagModel.topic == topic)
        instance = self._session.scalar(stmt)
        return await self._get_entity(instance) if instance else None

    @override
    async def get_by_plant_id(self, plant_id: GenericUUID) -> list[SensorTagEntity]:
        stmt = select(SensorTagModel).where(SensorTagModel.plant.has(PlantModel.id == plant_id))
        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def append_time_series(
        self, sensor_tag_id: GenericUUID, timestamp: datetime, value: float
    ) -> None:
        stmt = insert(TimeSeriesModel).values(
            sensor_tag_id=sensor_tag_id,
            timestamp=timestamp,
            value=value,
        )
        _ = self._session.execute(stmt)

    @override
    async def get_latest_values(
        self, sensor_tag_ids: list[GenericUUID], start_time: datetime, end_time: datetime
    ) -> dict[GenericUUID, dict[datetime, float | None]]:
        stmt = (
            select(TimeSeriesModel)
            .where(
                TimeSeriesModel.sensor_tag_id.in_(sensor_tag_ids),
                TimeSeriesModel.timestamp.between(start_time, end_time),
            )
            .order_by(TimeSeriesModel.timestamp.desc())
        )

        instances = self._session.scalars(stmt).all()
        result: dict[GenericUUID, dict[datetime, float | None]] = {
            tag_id: {
                start_time.replace(second=0, microsecond=0) + timedelta(minutes=i): None
                for i in range(int((end_time - start_time).total_seconds() // 60) + 1)
            }
            for tag_id in sensor_tag_ids
        }
        for instance in instances:
            result[GenericUUID(instance.sensor_tag_id.hex)][
                instance.timestamp.replace(second=0, microsecond=0)
            ] = instance.value
        return result

    @override
    async def _entity_to_model(self, entity: SensorTagEntity) -> SensorTagModel:
        if (instance := self._session.get(SensorTagModel, entity.id)) is None:
            instance = SensorTagModel(
                id=entity.id,
                name=entity.name,
                data_type=entity.data_type,
                topic=entity.topic.topic,
                control=entity.control,
                gateway_id=entity.gateway_id,
            )
        else:
            instance.name = entity.name
            instance.data_type = entity.data_type
            instance.topic = entity.topic.topic
            instance.control = entity.control
            instance.gateway_id = entity.gateway_id
        return instance

    @override
    async def _model_to_entity(self, model: SensorTagModel) -> SensorTagEntity:
        return SensorTagEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            data_type=model.data_type,
            topic=MQTTTopic(topic=model.topic),
            control=model.control,
            gateway_id=GenericUUID(model.gateway_id.hex),
            timestamp=TimestampMetaData(created_at=model.created_at, updated_at=model.updated_at),
        )
