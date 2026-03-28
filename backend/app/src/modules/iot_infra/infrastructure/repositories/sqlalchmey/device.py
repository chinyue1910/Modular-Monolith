from typing import overload, override

from sqlalchemy import select
from sqlalchemy.orm import aliased, joinedload, selectinload
from sqlalchemy.sql import Select

from src.modules.identity.infrastructure.models import Role as RoleModel
from src.modules.identity.infrastructure.models import User as UserModel
from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Creator as CreatorEntity
from ....domain.entities import Device as DeviceEntity
from ....domain.repositories import DeviceRepository
from ...models import Device as DeviceModel
from ...models import Node as NodeModel
from ...models import NodeDevice as NodeDeviceModel
from ...models import Plant as PlantModel
from ...models import SensorTag as SensorTagModel


class SqlAlchemyDeviceRepository(
    DeviceRepository, SqlAlchemyGenericRepository[DeviceEntity, DeviceModel]
):
    orm_model: type[DeviceModel] = DeviceModel

    @property
    @override
    def _default_stmt(self) -> Select[tuple[DeviceModel]]:
        return select(DeviceModel).options(
            selectinload(DeviceModel.sensor_tags).load_only(SensorTagModel.id),
            joinedload(DeviceModel.created_by).load_only(UserModel.id, UserModel.name),
        )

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
        stmt = self._default_stmt.where(DeviceModel.plant_id == plant_id)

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
            select(NodeModel).where(NodeModel.id == node_id).cte(name="descendants", recursive=True)
        )
        recursive = select(NodeModel).join(cte, NodeModel.parent_id == cte.c.id)
        cte = aliased(NodeModel, cte.union_all(recursive))

        stmt = self._default_stmt.join(
            NodeDeviceModel, DeviceModel.id == NodeDeviceModel.device_id
        ).join(cte, NodeDeviceModel.node_id == cte.id)
        if device_type is not None:
            stmt = stmt.where(DeviceModel.device_type == device_type)

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).unique().all()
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
            self._default_stmt.join(DeviceModel.plant)
            .join(PlantModel.roles)
            .where(RoleModel.users.any(UserModel.id == user_id), RoleModel.active.is_(True))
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
                device_type=DeviceTypeEnum(entity.device_category.en_name),
                plant_id=entity.plant_id,
                sensor_tags=sensor_tags,
            )
        else:
            instance.name = entity.name
            instance.device_type = DeviceTypeEnum(entity.device_category.en_name)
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
