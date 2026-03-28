from typing import overload, override

from sqlalchemy import select
from sqlalchemy.orm import aliased, joinedload, selectinload
from sqlalchemy.sql import Select

from src.modules.identity.infrastructure.models import Role as RoleModel
from src.modules.identity.infrastructure.models import User as UserModel
from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.value_objects import GenericUUID, DeviceTypeEnum
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Creator as CreatorEntity
from ....domain.entities import Node as NodeEntity
from ....domain.repositories import NodeRepository
from ...models import Device as DeviceModel
from ...models import Node as NodeModel
from ...models import Plant as PlantModel


class SqlAlchemyNodeRepository(NodeRepository, SqlAlchemyGenericRepository[NodeEntity, NodeModel]):
    orm_model: type[NodeModel] = NodeModel

    @property
    @override
    def _default_stmt(self) -> Select[tuple[NodeModel]]:
        return select(NodeModel).options(
            selectinload(NodeModel.children).load_only(NodeModel.id),
            selectinload(NodeModel.devices).load_only(DeviceModel.id),
            joinedload(NodeModel.created_by).load_only(UserModel.id, UserModel.name),
        )

    @override
    async def get_ancestors(
        self, node_id: GenericUUID, include_self: bool = False
    ) -> list[NodeEntity]:
        cte = select(NodeModel).where(NodeModel.id == node_id).cte(name="ancestors", recursive=True)
        recursive = select(NodeModel).join(cte, NodeModel.id == cte.c.parent_id)
        cte = aliased(NodeModel, cte.union_all(recursive))

        stmt = select(cte).options(
            selectinload(cte.children).load_only(NodeModel.id),
            selectinload(cte.devices).load_only(DeviceModel.id),
            joinedload(cte.created_by).load_only(UserModel.id, UserModel.name),
        )

        if not include_self:
            stmt = stmt.where(cte.id != node_id)

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_type: DeviceTypeEnum | None = None,
        page: None = None,
        size: None = None,
    ) -> list[NodeEntity]: ...

    @overload
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_type: DeviceTypeEnum | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[NodeEntity]]: ...

    @override
    async def get_by_plant_id(
        self,
        plant_id: GenericUUID,
        device_type: DeviceTypeEnum | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[NodeEntity] | tuple[int, list[NodeEntity]]:
        stmt = self._default_stmt.where(NodeModel.plant_id == plant_id)

        if device_type is not None:
            stmt = stmt.where(NodeModel.devices.any(DeviceModel.device_type == device_type))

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
    ) -> list[NodeEntity]: ...

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        device_type: DeviceTypeEnum | None = None,
        page: int = 1,
        size: int = 10,
    ) -> tuple[int, list[NodeEntity]]: ...

    @override
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        device_type: DeviceTypeEnum | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[NodeEntity] | tuple[int, list[NodeEntity]]:
        stmt = (
            self._default_stmt.join(NodeModel.plant)
            .join(PlantModel.roles)
            .where(
                RoleModel.users.any(UserModel.id == user_id),
                RoleModel.active.is_(True),
            )
        )
        if device_type is not None:
            stmt = stmt.where(NodeModel.devices.any(DeviceModel.device_type == device_type))

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).unique().all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def _entity_to_model(self, entity: NodeEntity) -> NodeModel:
        stmt = select(NodeModel).where(NodeModel.id.in_(entity.node_ids))
        nodes = self._session.scalars(stmt).all()
        stmt = select(DeviceModel).where(DeviceModel.id.in_(entity.device_ids))
        devices = self._session.scalars(stmt).all()

        if (instance := self._session.get(NodeModel, entity.id)) is None:
            instance = NodeModel(
                id=entity.id,
                name=entity.name,
                plant_id=entity.plant_id,
                parent_id=entity.parent_id,
                children=nodes,
                devices=devices,
            )
        else:
            instance.name = entity.name
            instance.plant_id = entity.plant_id
            instance.parent_id = entity.parent_id
            instance.children.clear()
            instance.children.extend(nodes)
            instance.devices.clear()
            instance.devices.extend(devices)

        return instance

    @override
    async def _model_to_entity(self, model: NodeModel) -> NodeEntity:
        return NodeEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            plant_id=GenericUUID(model.plant_id.hex),
            parent_id=GenericUUID(model.parent_id.hex) if model.parent_id else None,
            node_ids=[GenericUUID(node.id.hex) for node in model.children],
            device_ids=[GenericUUID(device.id.hex) for device in model.devices],
            creator=(
                CreatorEntity(id=GenericUUID(model.created_by_id.hex), name=model.creator)
                if model.created_by and model.created_by_id
                else None
            ),
            timestamp=TimestampMetaData(created_at=model.created_at, updated_at=model.updated_at),
        )
