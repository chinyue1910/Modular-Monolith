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
from src.seedwork.domain.registries import DeviceTypeRegistry

from ....domain.entities import Creator as CreatorEntity
from ....domain.entities import Device as DeviceEntity
from ....domain.repositories import DeviceRepository
from ...models import (
    Device as DeviceModel,
)
from ...models import (
    Plant as PlantModel,
)
from ...models import (
    SensorTag as SensorTagModel,
)


class SqlAlchemyDeviceRepository(
    DeviceRepository, SqlAlchemyGenericRepository[DeviceEntity, DeviceModel]
):
    orm_model = DeviceModel

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        page: None = None,
        size: None = None,
    ) -> list[DeviceEntity]: ...

    @overload
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[DeviceEntity]]: ...

    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[DeviceEntity] | tuple[int, list[DeviceEntity]]:
        stmt = select(DeviceModel).where(DeviceModel.plant_id == plant_id)

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: None = None, size: None = None
    ) -> list[DeviceEntity]: ...

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[DeviceEntity]]: ...

    async def get_by_user_id(
        self, user_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[DeviceEntity] | tuple[int, list[DeviceEntity]]:
        stmt = (
            select(DeviceModel)
            .join(DeviceModel.plant)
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

    async def _entity_to_model(self, entity: DeviceEntity) -> DeviceModel:
        stmt = select(SensorTagModel).where(SensorTagModel.id.in_(entity.sensor_tag_ids))
        sensor_tags = self._session.scalars(stmt).all()

        return DeviceModel(
            **entity.to_dict(exclude={"device_type", "sensor_tag_ids", "creator", "timestamp"}),
            device_type=entity.device_type.en_name,
            sensor_tags=sensor_tags,
        )

    async def _model_to_entity(self, model: DeviceModel) -> DeviceEntity:
        return DeviceEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            plant_id=GenericUUID(model.plant_id.hex),
            device_type=DeviceTypeRegistry.get_by_type(model.device_type),
            sensor_tag_ids=[GenericUUID(sensor_tag.id.hex) for sensor_tag in model.sensor_tags],
            creator=(
                CreatorEntity(id=GenericUUID(model.created_by_id.hex), name=model.creator)
                if model.created_by and model.created_by_id
                else None
            ),
            timestamp=TimestampMetaData(created_at=model.created_at, updated_at=model.updated_at),
        )
