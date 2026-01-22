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
from ....domain.entities import Node as NodeEntity
from ....domain.repositories import NodeRepository
from ...models import (
    Node as NodeModel,
)
from ...models import (
    Plant as PlantModel,
)
from ...models import SensorTag as SensorTagModel


class SqlAlchemyNodeRepository(NodeRepository, SqlAlchemyGenericRepository[NodeEntity, NodeModel]):
    orm_model: type[NodeModel] = NodeModel

    @override
    async def get_ancestors(
        self, node_id: GenericUUID, include_self: bool = False
    ) -> list[NodeEntity]:
        cte = select(NodeModel).where(NodeModel.id == node_id).cte(name="ancestors", recursive=True)
        recursive = select(NodeModel).join(cte, NodeModel.id == cte.c.parent_id)
        cte = aliased(NodeModel, cte.union_all(recursive))

        stmt = select(cte)

        if not include_self:
            stmt = stmt.where(cte.id != node_id)

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @overload
    async def get_by_plant_id_with_device_type(
        self, plant_id: GenericUUID | None, device_type: str, page: None = None, size: None = None
    ) -> list[NodeEntity]: ...

    @overload
    async def get_by_plant_id_with_device_type(
        self, plant_id: GenericUUID | None, device_type: str, page: int = 1, size: int = 10
    ) -> tuple[int, list[NodeEntity]]: ...

    @override
    async def get_by_plant_id_with_device_type(
        self,
        plant_id: GenericUUID | None,
        device_type: str,
        page: int | None = None,
        size: int | None = None,
    ) -> list[NodeEntity] | tuple[int, list[NodeEntity]]:
        if plant_id is None:
            condition = NodeModel.plant_id.is_not(None)
        else:
            condition = NodeModel.plant_id == plant_id

        cte = (
            select(NodeModel)
            .where(condition, NodeModel.device_type == device_type)
            .cte(name="ancestors", recursive=True)
        )
        recursive = select(NodeModel).join(cte, NodeModel.id == cte.c.parent_id)
        cte = aliased(NodeModel, cte.union_all(recursive))

        stmt = select(cte)

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        only_device_node: bool = False,
        page: None = None,
        size: None = None,
    ) -> list[NodeEntity]: ...

    @overload
    async def get_by_plant_id(
        self, plant_id: GenericUUID, only_device_node: bool = False, page: int = 1, size: int = 10
    ) -> tuple[int, list[NodeEntity]]: ...

    @override
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        only_device_node: bool = False,
        page: int | None = None,
        size: int | None = None,
    ) -> list[NodeEntity] | tuple[int, list[NodeEntity]]:
        stmt = select(NodeModel).where(NodeModel.plant_id == plant_id)

        if only_device_node:
            stmt = stmt.where(NodeModel.device_type.is_not(None))

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        only_device_node: bool = False,
        page: None = None,
        size: None = None,
    ) -> list[NodeEntity]: ...

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, only_device_node: bool = False, page: int = 1, size: int = 10
    ) -> tuple[int, list[NodeEntity]]: ...

    @override
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        only_device_node: bool = False,
        page: int | None = None,
        size: int | None = None,
    ) -> list[NodeEntity] | tuple[int, list[NodeEntity]]:
        stmt = (
            select(NodeModel)
            .join(NodeModel.plant)
            .join(PlantModel.roles)
            .where(
                RoleModel.users.any(UserModel.id == user_id.hex),
                RoleModel.active.is_(True),
            )
        )

        if only_device_node:
            stmt = stmt.where(NodeModel.device_type.is_not(None))

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def _entity_to_model(self, entity: NodeEntity) -> NodeModel:
        stmt = select(NodeModel).where(NodeModel.id.in_(entity.node_ids))
        nodes = self._session.scalars(stmt).all()
        stmt = select(SensorTagModel).where(SensorTagModel.id.in_(entity.sensor_tag_ids))
        sensor_tags = self._session.scalars(stmt).all()

        if (instance := self._session.get(NodeModel, entity.id)) is None:
            instance = NodeModel(
                id=entity.id,
                name=entity.name,
                device_type=entity.device_type.en_name if entity.device_type else None,
                plant_id=entity.plant_id,
                parent_id=entity.parent_id,
                children=nodes,
                sensor_tags=sensor_tags,
            )
        else:
            instance.name = entity.name
            instance.device_type = entity.device_type.en_name if entity.device_type else None
            instance.plant_id = entity.plant_id
            instance.parent_id = entity.parent_id
            instance.children.clear()
            instance.children.extend(nodes)
            instance.sensor_tags.clear()
            instance.sensor_tags.extend(sensor_tags)

        return instance

    @override
    async def _model_to_entity(self, model: NodeModel) -> NodeEntity:
        return NodeEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            device_type=(
                DeviceTypeRegistry.get_by_type(DeviceTypeEnum(model.device_type))
                if model.device_type
                else None
            ),
            plant_id=GenericUUID(model.plant_id.hex),
            parent_id=GenericUUID(model.parent_id.hex) if model.parent_id else None,
            node_ids=[GenericUUID(node.id.hex) for node in model.children],
            sensor_tag_ids=[GenericUUID(sensor_tag.id.hex) for sensor_tag in model.sensor_tags],
            creator=(
                CreatorEntity(id=GenericUUID(model.created_by_id.hex), name=model.creator)
                if model.created_by and model.created_by_id
                else None
            ),
            timestamp=TimestampMetaData(created_at=model.created_at, updated_at=model.updated_at),
        )
