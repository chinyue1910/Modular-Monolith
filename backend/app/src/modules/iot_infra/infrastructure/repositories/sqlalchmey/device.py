from typing import overload, override

from sqlalchemy import select
from sqlalchemy.orm import aliased

from src.modules.identity.infrastructure.models import (
    Role as RoleModel,
)
from src.modules.identity.infrastructure.models import (
    User as UserModel,
)
from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.value_objects import GenericUUID, DeviceTypeEnum
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Creator as CreatorEntity
from src.seedwork.domain.registries import DeviceTypeRegistry
from ....domain.entities import Device as DeviceEntity
from ....domain.repositories import DeviceRepository
from ...models import (
    Node as DeviceModel,
)
from ...models import (
    Plant as PlantModel,
)
from ...models import SensorTag as SensorTagModel
from src.seedwork.infrastructure.database import SoftDeleteMixin


class SqlAlchemyDeviceRepository(
    DeviceRepository, SqlAlchemyGenericRepository[DeviceEntity, DeviceModel]
):
    orm_model: type[DeviceModel] = DeviceModel

    @override
    async def get_by_id(
        self, entity_id: GenericUUID, skip_filter: bool = False
    ) -> DeviceEntity | None:
        stmt = (
            select(DeviceModel)
            .where(DeviceModel.id == entity_id, DeviceModel.device_type.is_not(None))
            .execution_options(
                skip_filter=skip_filter and issubclass(self.orm_model, SoftDeleteMixin)
            )
        )
        instance = self._session.scalar(stmt)
        return await self._get_entity(instance) if instance else None

    @override
    async def get_by_ids(
        self, entity_ids: list[GenericUUID], skip_filter: bool = False
    ) -> list[DeviceEntity]:
        stmt = (
            select(DeviceModel)
            .where(DeviceModel.id.in_(entity_ids), DeviceModel.device_type.is_not(None))
            .execution_options(
                skip_filter=skip_filter and issubclass(self.orm_model, SoftDeleteMixin)
            )
        )
        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @overload
    async def get_all(
        self, page: None = None, size: None = None, skip_filter: bool = False
    ) -> list[DeviceEntity]: ...

    @overload
    async def get_all(
        self, page: int = 1, size: int = 10, skip_filter: bool = False
    ) -> tuple[int, list[DeviceEntity]]: ...

    @override
    async def get_all(
        self, page: int | None = None, size: int | None = None, skip_filter: bool = False
    ) -> list[DeviceEntity] | tuple[int, list[DeviceEntity]]:
        stmt = (
            select(DeviceModel)
            .where(DeviceModel.device_type.is_not(None))
            .execution_options(skip_filter=skip_filter and issubclass(DeviceModel, SoftDeleteMixin))
        )
        if page is not None and size is not None:
            total, instances = await self._paginate(stmt, page or 1, size or 10)
            return total, [await self._get_entity(instance) for instance in instances]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_type: DeviceTypeEnum | None = None,
        page: None = None,
        size: None = None,
    ) -> list[DeviceEntity]: ...

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_type: DeviceTypeEnum | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[DeviceEntity]]: ...

    @override
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_type: DeviceTypeEnum | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[DeviceEntity] | tuple[int, list[DeviceEntity]]:
        stmt = select(DeviceModel).where(
            DeviceModel.plant_id == plant_id, DeviceModel.device_type.is_not(None)
        )
        if device_type is not None:
            stmt = stmt.where(DeviceModel.device_type == device_type)

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @overload
    async def get_by_node_id(
        self,
        node_id: GenericUUID,
        device_type: DeviceTypeEnum | None = None,
        page: None = None,
        size: None = None,
    ) -> list[DeviceEntity]: ...

    @overload
    async def get_by_node_id(
        self,
        node_id: GenericUUID,
        device_type: DeviceTypeEnum | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[DeviceEntity]]: ...

    @override
    async def get_by_node_id(
        self,
        node_id: GenericUUID,
        device_type: DeviceTypeEnum | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[DeviceEntity] | tuple[int, list[DeviceEntity]]:
        cte = (
            select(DeviceModel)
            .where(DeviceModel.id == node_id)
            .cte(name="descendants", recursive=True)
        )
        recursive = select(DeviceModel).join(cte, DeviceModel.parent_id == cte.c.id)
        cte = aliased(DeviceModel, cte.union_all(recursive))

        stmt = select(cte).where(cte.device_type.is_not(None))
        if device_type is not None:
            stmt = stmt.where(cte.device_type == device_type)

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        device_type: DeviceTypeEnum | None = None,
        page: None = None,
        size: None = None,
    ) -> list[DeviceEntity]: ...

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        device_type: DeviceTypeEnum | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[DeviceEntity]]: ...

    @override
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        device_type: DeviceTypeEnum | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[DeviceEntity] | tuple[int, list[DeviceEntity]]:
        stmt = (
            select(DeviceModel)
            .join(DeviceModel.plant)
            .join(PlantModel.roles)
            .where(
                RoleModel.users.any(UserModel.id == user_id),
                RoleModel.active.is_(True),
                DeviceModel.device_type.is_not(None),
            )
        )
        if device_type is not None:
            stmt = stmt.where(DeviceModel.device_type == device_type)

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def _entity_to_model(self, entity: DeviceEntity) -> DeviceModel:
        stmt = select(SensorTagModel).where(SensorTagModel.id.in_(entity.sensor_tag_ids))
        sensor_tags = self._session.scalars(stmt).all()

        if (instance := self._session.get(DeviceModel, entity.id)) is None:
            instance = DeviceModel(
                id=entity.id,
                name=entity.name,
                device_type=DeviceTypeEnum(entity.device_category.en_name)
                if entity.device_category
                else None,
                plant_id=entity.plant_id,
                sensor_tags=sensor_tags,
            )
        else:
            instance.name = entity.name
            instance.device_type = (
                DeviceTypeEnum(entity.device_category.en_name) if entity.device_category else None
            )
            instance.plant_id = entity.plant_id
            instance.sensor_tags.clear()
            instance.sensor_tags.extend(sensor_tags)

        return instance

    @override
    async def _model_to_entity(self, model: DeviceModel) -> DeviceEntity:
        return DeviceEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            device_category=DeviceTypeRegistry.get_by_type(DeviceTypeEnum(model.device_type)),
            plant_id=GenericUUID(model.plant_id.hex),
            sensor_tag_ids=[GenericUUID(sensor_tag.id.hex) for sensor_tag in model.sensor_tags],
            creator=(
                CreatorEntity(id=GenericUUID(model.created_by_id.hex), name=model.creator)
                if model.created_by and model.created_by_id
                else None
            ),
            timestamp=TimestampMetaData(created_at=model.created_at, updated_at=model.updated_at),
        )
